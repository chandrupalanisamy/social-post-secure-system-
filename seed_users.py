import sys, os
from app import app, mysql
from werkzeug.security import generate_password_hash

test_users = [
    ('fiona', 'fiona@test.com', 'password', '1,2,3'),
    ('george', 'george@test.com', 'password', '1,2,3'),
    ('hannah', 'hannah@test.com', 'password', '1,2,3'),
    ('ian', 'ian@test.com', 'password', '1,2,3'),
    ('jane', 'jane@test.com', 'password', '1,2,3')
]

if __name__ == '__main__':
    with app.app_context():
        cur = mysql.connection.cursor()
        for username, email, pw, pattern in test_users:
            cur.execute("SELECT id FROM users WHERE username=%s", (username,))
            if not cur.fetchone():
                pw_hash = generate_password_hash(pw)
                cur.execute(
                    "INSERT INTO users (username, email, password_hash, pixel_pattern) VALUES (%s,%s,%s,%s)",
                    (username, email, pw_hash, pattern)
                )
                print(f"[+] Added user: {username} / password | pixel: 1,2,3")
        mysql.connection.commit()
        cur.close()
        print("Done seeding users.")
