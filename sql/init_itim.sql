/* =====================================================================
   ITIM DATABASE INITIALIZATION SCRIPT
   Creates database, tables, relationships and inserts sample data.
   Run with:  mysql -u root -p < init_itim.sql
===================================================================== */

CREATE DATABASE IF NOT EXISTS itim
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE itim;


/* =====================================================================
   USERS TABLE
===================================================================== */

CREATE TABLE IF NOT EXISTS users (
  user_id INT NOT NULL AUTO_INCREMENT,
  username VARCHAR(100) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  role ENUM('admin','employee') NOT NULL DEFAULT 'employee',
  full_name VARCHAR(150),
  email VARCHAR(150),
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   ASSETS TABLE  (WITH OWNER COLUMN as required by Flask app)
===================================================================== */

CREATE TABLE IF NOT EXISTS assets (
  asset_id INT NOT NULL AUTO_INCREMENT,
  asset_name VARCHAR(255) NOT NULL,
  asset_type VARCHAR(100) NOT NULL,
  owner VARCHAR(150),                    -- ✔ REQUIRED BY FLASK APP
  purchase_date DATE,
  status VARCHAR(100),
  cost DECIMAL(10,2),
  user_id INT NULL,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (asset_id),
  INDEX (user_id),
  CONSTRAINT fk_assets_user
    FOREIGN KEY (user_id) REFERENCES users(user_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   AUDIT LOGS TABLE
===================================================================== */

CREATE TABLE IF NOT EXISTS audit_logs (
  id INT NOT NULL AUTO_INCREMENT,
  user_id INT NULL,
  asset_id INT NULL,
  action VARCHAR(100),
  details TEXT,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  INDEX (user_id),
  INDEX (asset_id),
  CONSTRAINT fk_audit_user
    FOREIGN KEY (user_id) REFERENCES users(user_id)
    ON DELETE SET NULL,
  CONSTRAINT fk_audit_asset
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   SAMPLE USERS (bcrypt hashed passwords)
===================================================================== */

INSERT INTO users (username, password_hash, role, full_name, email)
VALUES
  ('admin1',
   '$2b$12$LaTQ/WTItGVTbspCWluLf.csO1M3PP1NHRptj6rzHqrFDQbXlwrAC',
   'admin', 'Admin One', 'admin1@example.com'),

  ('employee1',
   '$2b$12$54GrkqAmaPmiwGhFfBILzOdKDCaR6vApUioZkHDkh/W2EcAEyf2lW',
   'employee', 'Employee One', 'emp1@example.com');


/* =====================================================================
   SAMPLE ASSETS  (OWNER INCLUDED)
===================================================================== */

INSERT INTO assets (asset_name, asset_type, owner, purchase_date, status, cost, user_id)
VALUES
  ('Dell Latitude 7420', 'Laptop',  'Employee One', '2023-01-15', 'active', 1200.00, 2),
  ('HP Monitor 24"',     'Monitor', 'Employee One', '2022-06-20', 'active', 199.99, 2);


/* =====================================================================
   LICENSES TABLE
===================================================================== */

CREATE TABLE IF NOT EXISTS licenses (
  license_id INT NOT NULL AUTO_INCREMENT,
  software_name VARCHAR(255) NOT NULL,
  license_key VARCHAR(255),
  license_type VARCHAR(100),
  total_seats INT DEFAULT 1,
  used_seats INT DEFAULT 0,
  expiry_date DATE,
  vendor_name VARCHAR(255),
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (license_id),
  UNIQUE KEY uq_software_name (software_name)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   INSTALLED SOFTWARE TABLE  (asset → software)
===================================================================== */

CREATE TABLE IF NOT EXISTS installed_software (
  id INT NOT NULL AUTO_INCREMENT,
  asset_id INT NOT NULL,
  software_name VARCHAR(255) NOT NULL,
  installed_on DATE,
  created_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (id),
  INDEX (asset_id),
  CONSTRAINT fk_installed_asset
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
    ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   COMPLIANCE SCANS TABLE
===================================================================== */

CREATE TABLE IF NOT EXISTS compliance_scans (
  scan_id INT NOT NULL AUTO_INCREMENT,
  asset_id INT NULL,
  license_id INT NULL,
  software_name VARCHAR(255) NOT NULL,
  is_compliant TINYINT(1) NOT NULL DEFAULT 0,
  scan_details TEXT,
  scanned_at TIMESTAMP NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (scan_id),
  INDEX (asset_id),
  INDEX (license_id),
  CONSTRAINT fk_scan_asset
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id)
    ON DELETE SET NULL,
  CONSTRAINT fk_scan_license
    FOREIGN KEY (license_id) REFERENCES licenses(license_id)
    ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;


/* =====================================================================
   NOTIFICATIONS TABLE
===================================================================== */

CREATE TABLE IF NOT EXISTS notifications (
  notification_id INT NOT NULL AUTO_INCREMENT,
  user_id INT NULL,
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


/* =====================================================================
   SAMPLE LICENSES
===================================================================== */

INSERT INTO licenses (
  software_name, license_key, license_type,
  total_seats, used_seats, expiry_date, vendor_name
)
VALUES
  ('Microsoft Office', 'OFFICE-XXXX', 'Subscription', 2, 1, '2026-01-01', 'Microsoft'),
  ('Adobe Photoshop',  'PS-YYYY',     'Perpetual',    1, 0, NULL, 'Adobe');


/* =====================================================================
   SAMPLE INSTALLED SOFTWARE
   (assets available: asset_id = 1 and 2)
===================================================================== */

INSERT INTO installed_software (asset_id, software_name, installed_on)
VALUES
  (1, 'Microsoft Office', '2024-02-10'),
  (2, 'Microsoft Office', '2024-03-01'),
  (1, 'Microsoft Office', '2024-04-05'),  -- 3 installs, seats=2 -> violation scenario
  (1, 'Some Unknown Tool', '2024-05-01'), -- unlicensed -> violation
  (2, 'Adobe Photoshop',   '2024-02-12'); -- valid


/* =====================================================================
   DONE
===================================================================== */

SELECT 'Initialization complete' AS info;
