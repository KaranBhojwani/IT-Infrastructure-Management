-- init_itim.sql
-- Creates the `itim` database, tables (users, assets, audit_logs) and inserts sample users.
-- Run with: mysql -u root -p < init_itim.sql

CREATE DATABASE IF NOT EXISTS `itim` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE `itim`;



/* ============================================
   USERS TABLE
============================================ */

CREATE TABLE IF NOT EXISTS `users` (
  `user_id` INT NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(100) NOT NULL UNIQUE,
  `password_hash` VARCHAR(255) NOT NULL,
  `role` ENUM('admin','employee') NOT NULL DEFAULT 'employee',
  `full_name` VARCHAR(150),
  `email` VARCHAR(150),
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`user_id`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;



/* ============================================
   ASSETS TABLE
============================================ */

CREATE TABLE IF NOT EXISTS `assets` (
  `asset_id` INT NOT NULL AUTO_INCREMENT,
  `asset_name` VARCHAR(255) NOT NULL,
  `asset_type` VARCHAR(100) NOT NULL,
  `purchase_date` DATE,
  `status` VARCHAR(100),
  `assigned_to` VARCHAR(150),
  `cost` DECIMAL(10,2),
  `user_id` INT NULL,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`asset_id`),
  INDEX (`user_id`),
  CONSTRAINT `fk_assets_user`
    FOREIGN KEY (`user_id`) REFERENCES `users`(`user_id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;



/* ============================================
   AUDIT LOGS TABLE
============================================ */

CREATE TABLE IF NOT EXISTS `audit_logs` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `user_id` INT NULL,
  `asset_id` INT NULL,
  `action` VARCHAR(100),
  `details` TEXT,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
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



/* ============================================
   SAMPLE USERS (bcrypt passwords)
============================================ */

INSERT INTO `users` (username, password_hash, role, full_name, email)
VALUES
  ('admin1',
   '$2b$12$LaTQ/WTItGVTbspCWluLf.csO1M3PP1NHRptj6rzHqrFDQbXlwrAC',
   'admin', 'Admin One', 'admin1@example.com'),

  ('employee1',
   '$2b$12$54GrkqAmaPmiwGhFfBILzOdKDCaR6vApUioZkHDkh/W2EcAEyf2lW',
   'employee', 'Employee One', 'emp1@example.com');



/* ============================================
   SAMPLE ASSETS
============================================ */

INSERT INTO `assets` (asset_name, asset_type, purchase_date, status, assigned_to, cost, user_id)
VALUES
  ('Dell Latitude 7420', 'Laptop', '2023-01-15', 'active', 'Employee One', 1200.00, 2),
  ('HP Monitor 24"', 'Monitor', '2022-06-20', 'active', 'Employee One', 199.99, 2);



/* ============================================
   DONE
============================================ */

SELECT 'Initialization complete' AS info;
