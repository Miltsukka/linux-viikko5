CREATE DATABASE IF NOT EXISTS viikko5 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE viikko5;
CREATE TABLE IF NOT EXISTS messages (
    id BIGINT AUTO_INCREMENT PRIMARY KEY,
    session_id VARCHAR(64) NOT NULL,
    role VARCHAR(20) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    INDEX idx_session (session_id, id)
);
-- Provision the password separately on the server; do not commit it.
-- Grant SELECT and INSERT on viikko5.* to week5web@localhost.
