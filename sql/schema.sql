-- ============================================================
-- Vision Sign – Real-Time AI Sign Language Translator
-- Database Schema (MySQL / MariaDB compatible)
-- ============================================================

CREATE DATABASE IF NOT EXISTS vision_sign
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE vision_sign;

-- ============================================================
-- 1. Users Table
-- ============================================================
CREATE TABLE IF NOT EXISTS users (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(255) DEFAULT NULL,          -- NULL for OAuth-only users
    avatar_url      VARCHAR(500) DEFAULT NULL,
    provider        ENUM('local','google','github') DEFAULT 'local',
    provider_id     VARCHAR(255) DEFAULT NULL,           -- OAuth provider user ID
    role            ENUM('user','admin') DEFAULT 'user',
    is_verified     TINYINT(1) DEFAULT 0,
    dark_mode       TINYINT(1) DEFAULT 1,
    language_pref   VARCHAR(10) DEFAULT 'en',
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    last_login      TIMESTAMP NULL,
    INDEX idx_email (email),
    INDEX idx_provider (provider, provider_id)
) ENGINE=InnoDB;

-- ============================================================
-- 2. Sessions Table (JWT + Session management)
-- ============================================================
CREATE TABLE IF NOT EXISTS sessions (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    token           VARCHAR(512) NOT NULL UNIQUE,
    ip_address      VARCHAR(45) DEFAULT NULL,
    user_agent      TEXT DEFAULT NULL,
    expires_at      TIMESTAMP NOT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_token (token),
    INDEX idx_user_sessions (user_id)
) ENGINE=InnoDB;

-- ============================================================
-- 3. Subscriptions Table
-- ============================================================
CREATE TABLE IF NOT EXISTS subscriptions (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL UNIQUE,
    plan            ENUM('free','premium','ngo_special') DEFAULT 'free',
    price           DECIMAL(10,2) DEFAULT 0.00,
    currency        VARCHAR(3) DEFAULT 'INR',
    billing_cycle   ENUM('monthly','yearly') DEFAULT 'monthly',
    starts_at       TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    expires_at      TIMESTAMP NULL,
    is_active       TINYINT(1) DEFAULT 1,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_sub (user_id),
    INDEX idx_plan (plan)
) ENGINE=InnoDB;

-- ============================================================
-- 4. Conversation History
-- ============================================================
CREATE TABLE IF NOT EXISTS history (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT NOT NULL,
    input_type      ENUM('sign','text','speech') NOT NULL,
    input_data      TEXT NOT NULL,
    output_type     ENUM('sign','text','speech') NOT NULL,
    output_data     TEXT NOT NULL,
    session_id      VARCHAR(64) DEFAULT NULL,
    duration_ms     INT DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
    INDEX idx_user_history (user_id),
    INDEX idx_created (created_at)
) ENGINE=InnoDB;

-- ============================================================
-- 5. AI Prediction Logs
-- ============================================================
CREATE TABLE IF NOT EXISTS ai_logs (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    user_id         INT DEFAULT NULL,
    prediction      VARCHAR(255) NOT NULL,
    confidence      DECIMAL(5,4) NOT NULL,              -- 0.0000 to 1.0000
    model_version   VARCHAR(50) DEFAULT 'v1.0',
    landmarks_data  JSON DEFAULT NULL,                   -- MediaPipe 21 landmarks
    input_frame     VARCHAR(500) DEFAULT NULL,           -- path to stored frame
    processing_ms   INT DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
    INDEX idx_prediction (prediction),
    INDEX idx_confidence (confidence),
    INDEX idx_user_logs (user_id)
) ENGINE=InnoDB;

-- ============================================================
-- 6. Contact Messages
-- ============================================================
CREATE TABLE IF NOT EXISTS contact_messages (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    name            VARCHAR(100) NOT NULL,
    email           VARCHAR(255) NOT NULL,
    subject         VARCHAR(255) DEFAULT NULL,
    message         TEXT NOT NULL,
    is_read         TINYINT(1) DEFAULT 0,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) ENGINE=InnoDB;

-- ============================================================
-- 7. Sign Dictionary (ISL Gestures)
-- ============================================================
CREATE TABLE IF NOT EXISTS sign_dictionary (
    id              INT AUTO_INCREMENT PRIMARY KEY,
    sign_label      VARCHAR(100) NOT NULL UNIQUE,
    category        ENUM('alphabet','word','phrase','number') DEFAULT 'word',
    description     TEXT DEFAULT NULL,
    animation_data  JSON DEFAULT NULL,                   -- 3D avatar keyframes
    image_url       VARCHAR(500) DEFAULT NULL,
    video_url       VARCHAR(500) DEFAULT NULL,
    created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_label (sign_label),
    INDEX idx_category (category)
) ENGINE=InnoDB;

-- ============================================================
-- Seed Data: ISL Alphabet Signs
-- ============================================================
INSERT INTO sign_dictionary (sign_label, category, description) VALUES
('A', 'alphabet', 'ISL sign for letter A'),
('B', 'alphabet', 'ISL sign for letter B'),
('C', 'alphabet', 'ISL sign for letter C'),
('D', 'alphabet', 'ISL sign for letter D'),
('E', 'alphabet', 'ISL sign for letter E'),
('F', 'alphabet', 'ISL sign for letter F'),
('G', 'alphabet', 'ISL sign for letter G'),
('H', 'alphabet', 'ISL sign for letter H'),
('I', 'alphabet', 'ISL sign for letter I'),
('J', 'alphabet', 'ISL sign for letter J'),
('K', 'alphabet', 'ISL sign for letter K'),
('L', 'alphabet', 'ISL sign for letter L'),
('M', 'alphabet', 'ISL sign for letter M'),
('N', 'alphabet', 'ISL sign for letter N'),
('O', 'alphabet', 'ISL sign for letter O'),
('P', 'alphabet', 'ISL sign for letter P'),
('Q', 'alphabet', 'ISL sign for letter Q'),
('R', 'alphabet', 'ISL sign for letter R'),
('S', 'alphabet', 'ISL sign for letter S'),
('T', 'alphabet', 'ISL sign for letter T'),
('U', 'alphabet', 'ISL sign for letter U'),
('V', 'alphabet', 'ISL sign for letter V'),
('W', 'alphabet', 'ISL sign for letter W'),
('X', 'alphabet', 'ISL sign for letter X'),
('Y', 'alphabet', 'ISL sign for letter Y'),
('Z', 'alphabet', 'ISL sign for letter Z');

INSERT INTO sign_dictionary (sign_label, category, description) VALUES
('Hello', 'word', 'ISL sign for Hello'),
('Thank You', 'word', 'ISL sign for Thank You'),
('Please', 'word', 'ISL sign for Please'),
('Sorry', 'word', 'ISL sign for Sorry'),
('Yes', 'word', 'ISL sign for Yes'),
('No', 'word', 'ISL sign for No'),
('Help', 'word', 'ISL sign for Help'),
('Water', 'word', 'ISL sign for Water'),
('Food', 'word', 'ISL sign for Food'),
('Good', 'word', 'ISL sign for Good'),
('Bad', 'word', 'ISL sign for Bad'),
('Love', 'word', 'ISL sign for Love'),
('Family', 'word', 'ISL sign for Family'),
('Friend', 'word', 'ISL sign for Friend'),
('School', 'word', 'ISL sign for School'),
('Doctor', 'word', 'ISL sign for Doctor'),
('Emergency', 'word', 'ISL sign for Emergency'),
('Name', 'word', 'ISL sign for Name'),
('How are you', 'phrase', 'ISL sign for How are you'),
('I am fine', 'phrase', 'ISL sign for I am fine');

-- ============================================================
-- Seed Data: Default Subscription Plans
-- ============================================================
-- Note: Free plans are auto-created on user registration
