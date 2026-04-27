import os, json, threading, time
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from flask_mysqldb import MySQL
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from functools import wraps
from config import Config
from flask_socketio import SocketIO, emit, join_room, leave_room

app = Flask(__name__)
app.config.from_object(Config)

mysql = MySQL(app)
socketio = SocketIO(app, cors_allowed_origins="*")

os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# ─── Helpers ────────────────────────────────────────────────────────────────
def allowed_file(filename):
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def get_cursor():
    return mysql.connection.cursor()

def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in first.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated

def pixel_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get('pixel_verified'):
            flash('Pixel authentication required.', 'warning')
            return redirect(url_for('pixel_auth'))
        return f(*args, **kwargs)
    return decorated

def are_friends(uid1, uid2):
    cur = get_cursor()
    cur.execute("""
        SELECT id FROM friends
        WHERE status='accepted'
          AND ((sender_id=%s AND receiver_id=%s)
            OR (sender_id=%s AND receiver_id=%s))
    """, (uid1, uid2, uid2, uid1))
    row = cur.fetchone()
    cur.close()
    return bool(row)

def get_user_by_id(uid):
    cur = get_cursor()
    cur.execute("SELECT * FROM users WHERE id=%s", (uid,))
    u = cur.fetchone()
    cur.close()
    return u

def get_user_by_username(username):
    cur = get_cursor()
    cur.execute("SELECT * FROM users WHERE username=%s", (username,))
    u = cur.fetchone()
    cur.close()
    return u

def background_cleanup():
    while True:
        try:
            with app.app_context():
                cur = mysql.connection.cursor()
                # Find expired posts with images
                cur.execute("SELECT id, image_path FROM posts WHERE expires_at IS NOT NULL AND expires_at <= NOW()")
                expired = cur.fetchall()
                
                if expired:
                    for post in expired:
                        # Delete image file
                        if post['image_path']:
                            filename = os.path.basename(post['image_path'])
                            fpath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                            if os.path.exists(fpath):
                                try:
                                    os.remove(fpath)
                                except:
                                    pass
                        
                        # Delete from DB
                        cur.execute("DELETE FROM posts WHERE id = %s", (post['id'],))
                    
                    mysql.connection.commit()
                    print(f"[*] Pureged {len(expired)} expired posts.")
                cur.close()
        except Exception as e:
            print(f"[Cleanup Error] {e}")
        time.sleep(60)

# ─── Auth Routes ─────────────────────────────────────────────────────────────
@app.route('/')
def index():
    if 'user_id' in session and session.get('pixel_verified'):
        return redirect(url_for('feed'))
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username'].strip()
        email    = request.form['email'].strip().lower()
        password = request.form['password']
        confirm  = request.form['confirm_password']
        pattern  = request.form.get('pixel_pattern', '').strip()

        if password != confirm:
            flash('Passwords do not match.', 'danger')
            return redirect(url_for('register'))

        if not pattern:
            flash('Please set a pixel authentication pattern.', 'danger')
            return redirect(url_for('register'))

        cur = get_cursor()
        cur.execute("SELECT id FROM users WHERE username=%s OR email=%s", (username, email))
        if cur.fetchone():
            flash('Username or email already taken.', 'danger')
            cur.close()
            return redirect(url_for('register'))

        pw_hash = generate_password_hash(password)
        cur.execute(
            "INSERT INTO users (username, email, password_hash, pixel_pattern) VALUES (%s,%s,%s,%s)",
            (username, email, pw_hash, pattern)
        )
        mysql.connection.commit()
        cur.close()
        flash('Account created! Please log in.', 'success')
        return redirect(url_for('login'))

    return render_template('auth/register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username'].strip()
        password = request.form['password']

        cur = get_cursor()
        cur.execute("SELECT * FROM users WHERE username=%s", (username,))
        user = cur.fetchone()
        cur.close()

        if user and check_password_hash(user['password_hash'], password):
            session['user_id']       = user['id']
            session['username']      = user['username']
            session['pixel_verified'] = False
            flash('Login successful! Please complete pixel authentication.', 'info')
            return redirect(url_for('pixel_auth'))
        else:
            flash('Invalid username or password.', 'danger')

    return render_template('auth/login.html')

@app.route('/pixel-auth', methods=['GET', 'POST'])
@login_required
def pixel_auth():
    if session.get('pixel_verified'):
        return redirect(url_for('feed'))

    if request.method == 'POST':
        entered = request.form.get('pixel_pattern', '').strip()
        user    = get_user_by_id(session['user_id'])
        stored  = user['pixel_pattern'] if user else ''

        if entered == stored:
            session['pixel_verified'] = True
            flash('Pixel authentication successful! Welcome.', 'success')
            return redirect(url_for('feed'))
        else:
            flash('Incorrect pixel pattern. Try again.', 'danger')

    return render_template('auth/pixel_auth.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))

# ─── Feed ────────────────────────────────────────────────────────────────────
@app.route('/feed')
@login_required
@pixel_required
def feed():
    uid = session['user_id']
    cur = get_cursor()

    # Get friend IDs
    cur.execute("""
        SELECT CASE WHEN sender_id=%s THEN receiver_id ELSE sender_id END AS fid
        FROM friends WHERE status='accepted' AND (sender_id=%s OR receiver_id=%s)
    """, (uid, uid, uid))
    friend_ids = [row['fid'] for row in cur.fetchall()]

    # Posts: own posts + friends private/public + others public
    if friend_ids:
        placeholders = ','.join(['%s'] * len(friend_ids))
        query = f"""
            SELECT p.*, u.username, u.avatar
            FROM posts p JOIN users u ON p.user_id = u.id
            WHERE p.user_id = %s
               OR (p.user_id IN ({placeholders}) )
               OR (p.privacy = 'public' AND p.user_id NOT IN ({placeholders}))
            ORDER BY p.created_at DESC
            LIMIT 50
        """
        params = [uid] + friend_ids + friend_ids
    else:
        query = """
            SELECT p.*, u.username, u.avatar
            FROM posts p JOIN users u ON p.user_id = u.id
            WHERE p.user_id = %s OR p.privacy = 'public'
            ORDER BY p.created_at DESC LIMIT 50
        """
        params = [uid]

    cur.execute(query, params)
    posts = cur.fetchall()

    # Attach likes count + liked status + comment count
    for post in posts:
        cur.execute("SELECT COUNT(*) AS cnt FROM likes WHERE post_id=%s", (post['id'],))
        post['like_count'] = cur.fetchone()['cnt']
        cur.execute("SELECT id FROM likes WHERE post_id=%s AND user_id=%s", (post['id'], uid))
        post['liked'] = bool(cur.fetchone())
        cur.execute("SELECT COUNT(*) AS cnt FROM comments WHERE post_id=%s", (post['id'],))
        post['comment_count'] = cur.fetchone()['cnt']
        post['is_friend'] = post['user_id'] in friend_ids

    # Friend requests for notification badge
    cur.execute("SELECT COUNT(*) AS cnt FROM friends WHERE receiver_id=%s AND status='pending'", (uid,))
    pending_count = cur.fetchone()['cnt']

    cur.close()
    return render_template('social/feed.html', posts=posts, pending_count=pending_count,
                           friend_ids=friend_ids)

# ─── Create Post ─────────────────────────────────────────────────────────────
@app.route('/post/create', methods=['GET', 'POST'])
@login_required
@pixel_required
def create_post():
    if request.method == 'POST':
        content = request.form.get('content', '').strip()
        privacy = request.form.get('privacy', 'public')
        image_path = None
        expires_at = None

        # Check for auto-delete
        if request.form.get('auto_delete') == 'on':
            expiry_val = request.form.get('expiry_time')
            if expiry_val:
                expires_at = expiry_val

        if 'image' in request.files:
            file = request.files['image']
            if file and file.filename and allowed_file(file.filename):
                fname = secure_filename(file.filename)
                fpath = os.path.join(app.config['UPLOAD_FOLDER'], fname)
                file.save(fpath)
                image_path = f'uploads/{fname}'

        if not content and not image_path:
            flash('Post must have content or an image.', 'warning')
            return redirect(url_for('create_post'))

        cur = get_cursor()
        cur.execute(
            "INSERT INTO posts (user_id, content, image_path, privacy, expires_at) VALUES (%s,%s,%s,%s,%s)",
            (session['user_id'], content, image_path, privacy, expires_at)
        )
        mysql.connection.commit()
        cur.close()
        flash('Post published!', 'success')
        return redirect(url_for('feed'))

    return render_template('social/create_post.html')

# ─── Profile ─────────────────────────────────────────────────────────────────
@app.route('/profile/<username>')
@login_required
@pixel_required
def profile(username):
    uid      = session['user_id']
    owner    = get_user_by_username(username)
    if not owner:
        flash('User not found.', 'danger')
        return redirect(url_for('feed'))

    is_self   = (uid == owner['id'])
    is_friend = are_friends(uid, owner['id'])

    cur = get_cursor()

    # Privacy filter
    if is_self or is_friend:
        cur.execute("SELECT * FROM posts WHERE user_id=%s ORDER BY created_at DESC", (owner['id'],))
    else:
        cur.execute("SELECT * FROM posts WHERE user_id=%s AND privacy='public' ORDER BY created_at DESC",
                    (owner['id'],))
    posts = cur.fetchall()

    for post in posts:
        cur.execute("SELECT COUNT(*) AS cnt FROM likes WHERE post_id=%s", (post['id'],))
        post['like_count'] = cur.fetchone()['cnt']
        cur.execute("SELECT id FROM likes WHERE post_id=%s AND user_id=%s", (post['id'], uid))
        post['liked'] = bool(cur.fetchone())

    # Friend request state
    request_status = None
    if not is_self:
        cur.execute("""
            SELECT status, sender_id FROM friends
            WHERE (sender_id=%s AND receiver_id=%s)
               OR (sender_id=%s AND receiver_id=%s)
        """, (uid, owner['id'], owner['id'], uid))
        row = cur.fetchone()
        if row:
            request_status = row['status']
            if row['status'] == 'pending' and row['sender_id'] == owner['id']:
                request_status = 'received'

    # Follower counts
    cur.execute("SELECT COUNT(*) AS cnt FROM friends WHERE (sender_id=%s OR receiver_id=%s) AND status='accepted'",
                (owner['id'], owner['id']))
    friend_count = cur.fetchone()['cnt']

    cur.execute("SELECT COUNT(*) AS cnt FROM posts WHERE user_id=%s", (owner['id'],))
    post_count = cur.fetchone()['cnt']

    cur.close()
    return render_template('social/profile.html', owner=owner, posts=posts,
                           is_self=is_self, is_friend=is_friend,
                           request_status=request_status,
                           friend_count=friend_count, post_count=post_count)

# ─── Friends ─────────────────────────────────────────────────────────────────
@app.route('/friends')
@login_required
@pixel_required
def friends_page():
    uid = session['user_id']
    cur = get_cursor()

    cur.execute("""
        SELECT u.id, u.username, u.avatar, f.type, f.status, f.sender_id
        FROM friends f
        JOIN users u ON u.id = CASE WHEN f.sender_id=%s THEN f.receiver_id ELSE f.sender_id END
        WHERE (f.sender_id=%s OR f.receiver_id=%s) AND f.status='accepted'
    """, (uid, uid, uid))
    accepted = cur.fetchall()

    cur.execute("""
        SELECT f.id, u.username, u.avatar, f.type, f.created_at
        FROM friends f JOIN users u ON u.id = f.sender_id
        WHERE f.receiver_id=%s AND f.status='pending'
    """, (uid,))
    pending_in = cur.fetchall()

    cur.execute("""
        SELECT f.id, u.username, u.avatar, f.status, f.created_at
        FROM friends f JOIN users u ON u.id = f.receiver_id
        WHERE f.sender_id=%s AND f.status='pending'
    """, (uid,))
    pending_out = cur.fetchall()

    # People you may know (not connected)
    cur.execute("""
        SELECT u.id, u.username, u.avatar FROM users u
        WHERE u.id != %s
          AND u.id NOT IN (
              SELECT CASE WHEN sender_id=%s THEN receiver_id ELSE sender_id END
              FROM friends WHERE sender_id=%s OR receiver_id=%s
          )
        LIMIT 10
    """, (uid, uid, uid, uid))
    suggestions = cur.fetchall()

    cur.close()
    return render_template('social/friends.html',
                           accepted=accepted, pending_in=pending_in,
                           pending_out=pending_out, suggestions=suggestions)

# ─── API endpoints ───────────────────────────────────────────────────────────
@app.route('/api/friend-request', methods=['POST'])
@login_required
@pixel_required
def send_friend_request():
    data        = request.get_json()
    receiver_id = data.get('receiver_id')
    req_type    = data.get('type', 'public')
    uid         = session['user_id']

    if not receiver_id or receiver_id == uid:
        return jsonify({'success': False, 'message': 'Invalid request'})

    cur = get_cursor()
    cur.execute("""
        SELECT id FROM friends
        WHERE (sender_id=%s AND receiver_id=%s)
           OR (sender_id=%s AND receiver_id=%s)
    """, (uid, receiver_id, receiver_id, uid))
    if cur.fetchone():
        cur.close()
        return jsonify({'success': False, 'message': 'Request already exists'})

    cur.execute(
        "INSERT INTO friends (sender_id, receiver_id, status, type) VALUES (%s,%s,'pending',%s)",
        (uid, receiver_id, req_type)
    )
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True, 'message': 'Friend request sent!'})

@app.route('/api/accept-friend', methods=['POST'])
@login_required
@pixel_required
def accept_friend():
    data       = request.get_json()
    request_id = data.get('request_id')
    action     = data.get('action', 'accept')
    uid        = session['user_id']

    new_status = 'accepted' if action == 'accept' else 'rejected'
    cur = get_cursor()
    cur.execute("""
        UPDATE friends SET status=%s
        WHERE id=%s AND receiver_id=%s
    """, (new_status, request_id, uid))
    mysql.connection.commit()
    cur.close()
    return jsonify({'success': True})

@app.route('/api/like', methods=['POST'])
@login_required
@pixel_required
def toggle_like():
    data    = request.get_json()
    post_id = data.get('post_id')
    uid     = session['user_id']
    cur     = get_cursor()

    cur.execute("SELECT id FROM likes WHERE post_id=%s AND user_id=%s", (post_id, uid))
    existing = cur.fetchone()
    if existing:
        cur.execute("DELETE FROM likes WHERE post_id=%s AND user_id=%s", (post_id, uid))
        liked = False
    else:
        cur.execute("INSERT INTO likes (post_id, user_id) VALUES (%s,%s)", (post_id, uid))
        liked = True
    mysql.connection.commit()

    cur.execute("SELECT COUNT(*) AS cnt FROM likes WHERE post_id=%s", (post_id,))
    count = cur.fetchone()['cnt']
    cur.close()
    return jsonify({'success': True, 'liked': liked, 'count': count})

@app.route('/api/comment', methods=['POST'])
@login_required
@pixel_required
def add_comment():
    data    = request.get_json()
    post_id = data.get('post_id')
    content = (data.get('content') or '').strip()
    uid     = session['user_id']

    if not content:
        return jsonify({'success': False, 'message': 'Comment cannot be empty'})

    cur = get_cursor()
    cur.execute("INSERT INTO comments (post_id, user_id, content) VALUES (%s,%s,%s)",
                (post_id, uid, content))
    mysql.connection.commit()

    cur.execute("""
        SELECT c.content, c.created_at, u.username, u.avatar
        FROM comments c JOIN users u ON u.id = c.user_id
        WHERE c.post_id=%s ORDER BY c.created_at DESC LIMIT 5
    """, (post_id,))
    comments = cur.fetchall()
    cur.close()

    # make datetime serializable
    for c in comments:
        c['created_at'] = c['created_at'].strftime('%b %d, %Y')

    return jsonify({'success': True, 'comments': comments})

@app.route('/api/comments/<int:post_id>')
@login_required
def get_comments(post_id):
    cur = get_cursor()
    cur.execute("""
        SELECT c.content, c.created_at, u.username, u.avatar
        FROM comments c JOIN users u ON u.id = c.user_id
        WHERE c.post_id=%s ORDER BY c.created_at ASC
    """, (post_id,))
    comments = cur.fetchall()
    cur.close()
    for c in comments:
        c['created_at'] = c['created_at'].strftime('%b %d, %Y %H:%M')
    return jsonify(comments)

@app.route('/search')
@login_required
@pixel_required
def search():
    q   = request.args.get('q', '').strip()
    uid = session['user_id']
    users = []
    if q:
        cur = get_cursor()
        cur.execute("""
            SELECT id, username, avatar FROM users
            WHERE username LIKE %s AND id != %s LIMIT 15
        """, (f'%{q}%', uid))
        users = cur.fetchall()
        cur.close()
    return render_template('social/search.html', users=users, q=q)

# ─── Chat / WebSockets ───────────────────────────────────────────────────────
@app.route('/chat')
@login_required
@pixel_required
def chat():
    uid = session['user_id']
    cur = get_cursor()
    # Accepted friends
    cur.execute("""
        SELECT u.id, u.username, u.avatar 
        FROM friends f
        JOIN users u ON u.id = CASE WHEN f.sender_id=%s THEN f.receiver_id ELSE f.sender_id END
        WHERE (f.sender_id=%s OR f.receiver_id=%s) AND f.status='accepted'
    """, (uid, uid, uid))
    friends = cur.fetchall()
    cur.close()
    
    active_user = request.args.get('user')
    
    return render_template('social/chat.html', friends=friends, active_user=active_user)

@app.route('/api/chat/history/<int:friend_id>')
@login_required
@pixel_required
def chat_history(friend_id):
    uid = session['user_id']
    
    if not are_friends(uid, friend_id):
        return jsonify({'success': False, 'message': 'Not friends'}), 403
        
    cur = get_cursor()
    cur.execute("""
        SELECT c.*, u.username 
        FROM messages c
        JOIN users u ON u.id = c.sender_id
        WHERE (c.sender_id=%s AND c.receiver_id=%s)
           OR (c.sender_id=%s AND c.receiver_id=%s)
        ORDER BY c.created_at ASC
    """, (uid, friend_id, friend_id, uid))
    messages = cur.fetchall()
    cur.close()
    
    for m in messages:
        m['created_at'] = m['created_at'].strftime('%b %d, %H:%M')
        
    return jsonify(messages)

@socketio.on('join')
def on_join(data):
    if 'user_id' not in session:
        return
    room = f"user_{session['user_id']}"
    join_room(room)

@socketio.on('send_message')
def handle_message(data):
    if 'user_id' not in session:
        return
        
    sender_id = session['user_id']
    receiver_id = data.get('receiver_id')
    content = data.get('content', '').strip()
    
    if not receiver_id or not content:
        return
        
    try:
        receiver_id = int(receiver_id)
    except:
        return

    if not are_friends(sender_id, receiver_id):
        return
        
    cur = get_cursor()
    cur.execute("INSERT INTO messages (sender_id, receiver_id, content) VALUES (%s,%s,%s)",
                (sender_id, receiver_id, content))
    msg_id = cur.lastrowid
    mysql.connection.commit()
    
    cur.execute("SELECT created_at FROM messages WHERE id=%s", (msg_id,))
    created_at = cur.fetchone()['created_at'].strftime('%b %d, %H:%M')
    cur.close()
    
    payload = {
        'id': msg_id,
        'sender_id': sender_id,
        'receiver_id': receiver_id,
        'content': content,
        'created_at': created_at,
        'username': session['username']
    }
    
    # Send to receiver's room and sender's room
    emit('new_message', payload, room=f"user_{receiver_id}")
    emit('new_message', payload, room=f"user_{sender_id}")

# ─── Error handlers ───────────────────────────────────────────────────────────
@app.errorhandler(403)
def forbidden(e):
    return render_template('errors/403.html'), 403

@app.errorhandler(404)
def not_found(e):
    return render_template('errors/404.html'), 404

# ─── Context processors ───────────────────────────────────────────────────────
@app.context_processor
def inject_user():
    user = None
    if 'user_id' in session:
        user = get_user_by_id(session['user_id'])
    return dict(current_user=user)

# ─── Seed admin (run once) ───────────────────────────────────────────────────
def seed_admin():
    try:
        cur = get_cursor()
        cur.execute("SELECT id FROM users WHERE username='admin'")
        if not cur.fetchone():
            pw = generate_password_hash('admin')
            cur.execute(
                "INSERT INTO users (username, email, password_hash, pixel_pattern) VALUES (%s,%s,%s,%s)",
                ('admin', 'admin@socialsecure.com', pw, '1,5,9')
            )
            mysql.connection.commit()
            print("[+] Admin user seeded: admin / admin  |  pixel: 1→5→9")
        cur.close()
    except Exception as e:
        print(f"[seed] {e}")

if __name__ == '__main__':
    with app.app_context():
        seed_admin()
    
    # Start background cleanup thread
    threading.Thread(target=background_cleanup, daemon=True).start()
    
    socketio.run(app, debug=True, port=5000, allow_unsafe_werkzeug=True)
