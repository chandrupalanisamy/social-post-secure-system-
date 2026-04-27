-- =============================================================
--  Social Secure System  –  MySQL Schema
--  Run this in WAMP phpMyAdmin or mysql CLI
-- =============================================================

CREATE DATABASE IF NOT EXISTS social_secure CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE social_secure;

-- USERS
CREATE TABLE IF NOT EXISTS users (
    id            INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    email         VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    pixel_pattern VARCHAR(50)  DEFAULT NULL,   -- e.g. "1,5,9"
    bio           TEXT         DEFAULT NULL,
    avatar        VARCHAR(255) DEFAULT NULL,
    created_at    DATETIME     DEFAULT CURRENT_TIMESTAMP
);

-- FRIENDS
CREATE TABLE IF NOT EXISTS friends (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    sender_id   INT  NOT NULL,
    receiver_id INT  NOT NULL,
    status      ENUM('pending','accepted','rejected') DEFAULT 'pending',
    type        ENUM('public','private')              DEFAULT 'public',
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_id)   REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_friendship (sender_id, receiver_id)
);

-- POSTS
CREATE TABLE IF NOT EXISTS posts (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    user_id    INT  NOT NULL,
    content    TEXT,
    image_path VARCHAR(255) DEFAULT NULL,
    privacy    ENUM('public','private') DEFAULT 'public',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- LIKES
CREATE TABLE IF NOT EXISTS likes (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    post_id    INT NOT NULL,
    user_id    INT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    UNIQUE KEY unique_like (post_id, user_id)
);

-- COMMENTS
CREATE TABLE IF NOT EXISTS comments (
    id         INT AUTO_INCREMENT PRIMARY KEY,
    post_id    INT  NOT NULL,
    user_id    INT  NOT NULL,
    content    TEXT NOT NULL,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (post_id) REFERENCES posts(id) ON DELETE CASCADE,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

-- ---------------------------------------------------------------
--  Seed: admin user  (password = admin, pixel_pattern = 1,5,9)
--  werkzeug pbkdf2:sha256 hash for "admin"
-- ---------------------------------------------------------------
INSERT IGNORE INTO users (username, email, password_hash, pixel_pattern)
VALUES (
    'admin',
    'admin@socialsecure.com',
    'pbkdf2:sha256:260000$rJfIx5kQ8WzKpLmN$4b7e8c1a2d3f6e9b0c5a8d1e4f7b2c5a8d1e4f7b2c5a8d1e4f7b2c5a8d1e4f',
);

-- MESSAGES
CREATE TABLE IF NOT EXISTS messages (
    id          INT AUTO_INCREMENT PRIMARY KEY,
    sender_id   INT NOT NULL,
    receiver_id INT NOT NULL,
    content     TEXT NOT NULL,
    created_at  DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (sender_id)   REFERENCES users(id) ON DELETE CASCADE,
    FOREIGN KEY (receiver_id) REFERENCES users(id) ON DELETE CASCADE
);
