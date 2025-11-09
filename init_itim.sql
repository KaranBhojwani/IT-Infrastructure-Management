-- ==========================================
-- ITIM DATABASE INITIALIZATION SCRIPT
-- Run using:
-- mysql -u root -p < sql/init_itim.sql
-- ==========================================

-- Create DB
CREATE DATABASE IF NOT EXISTS `itim`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `itim`;

-- ==========================================
-- USERS TABLE
-- ==========================================
DROP TABLE IF EXISTS `users`;

CREATE TABLE `users` (
  `user_id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(100) NOT NULL UNIQUE,
  `password_hash` VARCHAR(255) NOT NULL,
  `role` ENUM('admin','employee') NOT NULL DEFAULT 'employee',
  `full_name` VARCHAR(150),
  `email` VARCHAR(150),
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ==========================================
-- ASSETS TABLE
-- ==========================================
DROP TABLE IF EXISTS `assets`;

CREATE TABLE `assets` (
  `asset_id` INT NOT NULL AUTO_INCREMENT,
  `name` VARCHAR(150) NOT NULL,
  `asset_type` VARCHAR(100),
  `owner` VARCHAR(150),
  `status` VARCHAR(50),
  `purchase_date` DATE DEFAULT NULL,
  `cost` DECIMAL(10,2) DEFAULT NULL,
  `user_id` INT NULL,
  PRIMARY KEY (`asset_id`),
  CONSTRAINT `fk_assets_user`
    FOREIGN KEY (`user_id`) REFERENCES `users`(`user_id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ==========================================
-- AUDIT LOGS TABLE
-- ==========================================
DROP TABLE IF EXISTS `audit_logs`;

CREATE TABLE `audit_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL,
  `asset_id` INT NULL,
  `action` VARCHAR(100),
  `details` TEXT,
  `created_at` TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX (`user_id`),
  INDEX (`asset_id`),
  CONSTRAINT `fk_audit_user`
    FOREIGN KEY (`user_id`) REFERENCES `users`(`user_id`)
    ON DELETE SET NULL,
  CONSTRAINT `fk_audit_asset`
    FOREIGN KEY (`asset_id`) REFERENCES `assets`(`asset_id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


-- ==========================================
-- SAMPLE USERS: ADMIN + MANI + SHAMAN
-- Password hash: bcrypt('password123')
-- ==========================================
INSERT INTO `users` (username, password_hash, role, full_name, email) VALUES
  ('admin1', '$2b$12$LaTQ/WTItGVTbspCWluLf.csO1M3PP1NHRptj6rzHqrFDQbXlwrAC', 'admin', 'Admin One', 'admin1@example.com'),
  ('mani',   '$2b$12$54GrkqAmaPmiwGhFfBILzOdKDCaR6vApUioZkHDkh/W2EcAEyf2lW', 'employee', 'Mani',   'mani@example.com'),
  ('shaman', '$2b$12$54GrkqAmaPmiwGhFfBILzOdKDCaR6vApUioZkHDkh/W2EcAEyf2lW', 'employee', 'Shaman', 'shaman@example.com');


-- ==========================================
-- SAMPLE ASSETS
-- ==========================================
INSERT INTO `assets` (name, asset_type, owner, status, purchase_date, cost, user_id) VALUES
  ('Dell Latitude 7420', 'Laptop',  'Mani',   'active', '2023-01-15', 1200.00, 2),
  ('HP Monitor 24"',     'Monitor', 'Shaman', 'active', '2022-06-20', 199.99, 3);


-- ==========================================
-- CREATE APPLICATION USER & PERMISSIONS
-- ==========================================
DROP USER IF EXISTS 'itimuser'@'localhost';

CREATE USER 'itimuser'@'localhost' IDENTIFIED BY 'itimpass123';

GRANT ALL PRIVILEGES ON itim.* TO 'itimuser'@'localhost';

FLUSH PRIVILEGES;


SELECT 'Initialization complete — ITIM DB created successfully!' AS info;

