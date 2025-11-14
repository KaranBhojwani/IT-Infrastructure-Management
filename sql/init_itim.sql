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


/* ============================================
   LICENSES TABLE
============================================ */

-- 1. licenses table
CREATE TABLE IF NOT EXISTS `licenses` (
  `license_id` INT NOT NULL AUTO_INCREMENT,
  `software_name` VARCHAR(255) NOT NULL,
  `license_key` VARCHAR(255) NULL,
  `license_type` VARCHAR(100),
  `total_seats` INT DEFAULT 1,
  `used_seats` INT DEFAULT 0,
  `expiry_date` DATE NULL,
  `vendor_name` VARCHAR(255),
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`license_id`),
  UNIQUE KEY `uq_software_name` (`software_name`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 2. installed_software table (maps asset -> software)
CREATE TABLE IF NOT EXISTS `installed_software` (
  `id` INT NOT NULL AUTO_INCREMENT,
  `asset_id` INT NOT NULL,
  `software_name` VARCHAR(255) NOT NULL,
  `installed_on` DATE NULL,
  `created_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`id`),
  INDEX (`asset_id`),
  CONSTRAINT `fk_installed_asset`
    FOREIGN KEY (`asset_id`) REFERENCES `assets`(`asset_id`)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- 3. compliance_scans table (store last scan results)
CREATE TABLE IF NOT EXISTS `compliance_scans` (
  `scan_id` INT NOT NULL AUTO_INCREMENT,
  `asset_id` INT NULL,
  `license_id` INT NULL,
  `software_name` VARCHAR(255) NOT NULL,
  `is_compliant` TINYINT(1) NOT NULL DEFAULT 0,
  `scan_details` TEXT,
  `scanned_at` TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (`scan_id`),
  INDEX (`asset_id`),
  INDEX (`license_id`),
  CONSTRAINT `fk_scan_asset`
    FOREIGN KEY (`asset_id`) REFERENCES `assets`(`asset_id`)
    ON DELETE SET NULL,
  CONSTRAINT `fk_scan_license`
    FOREIGN KEY (`license_id`) REFERENCES `licenses`(`license_id`)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


--4.  Notifications table for expiry alerts
CREATE TABLE IF NOT EXISTS notifications (
  notification_id INT NOT NULL AUTO_INCREMENT,
  user_id INT NULL,                -- who created it (system user or null)
  license_id INT NULL,
  title VARCHAR(255) NOT NULL,
  message TEXT,
  is_read TINYINT(1) NOT NULL DEFAULT 0,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (notification_id),
  INDEX (license_id),
  CONSTRAINT fk_notification_license
    FOREIGN KEY (license_id) REFERENCES licenses(license_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* ============================================
   SAMPLE LICENSES
============================================ */

INSERT INTO licenses (
    software_name,
    license_key,
    license_type,
    total_seats,
    used_seats,
    expiry_date,
    vendor_name
)
VALUES
    ('Microsoft Office', 'OFFICE-XXXX', 'Subscription', 2, 1, '2026-01-01', 'Microsoft'),
    ('Adobe Photoshop', 'PS-YYYY', 'Perpetual', 1, 0, NULL, 'Adobe');

INSERT INTO assets (asset_name, asset_type, purchase_date, status, owner, cost, user_id)
VALUES
  ('Dell Latitude 7420', 'Laptop', '2023-01-15', 'active', 'Mani', 1200.00, 2),
  ('HP Monitor 24"', 'Monitor', '2022-06-20', 'active', 'Shaman', 199.99, 3),
  ('Workstation-01', 'Desktop', '2022-07-01', 'active', 'John', 850.00, 2);


INSERT INTO installed_software (asset_id, software_name, installed_on)
VALUES
  (3, 'Microsoft Office', '2024-02-10'),
  (4, 'Microsoft Office', '2024-03-01'),
  (3, 'Microsoft Office', '2024-04-05'),  -- total 3 Office installs (license = 2) => violation
  (3, 'Some Unknown Tool', '2024-05-01'),  -- unlicensed => violation
  (4, 'Adobe Photoshop', '2024-02-12');    -- licensed => OK

