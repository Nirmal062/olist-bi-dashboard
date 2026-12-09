-- ============================================================
--  Smart Marketing System — Database Setup Script
--  Run this in MySQL Workbench or MySQL CLI before launching
--  the application.
-- ============================================================

CREATE DATABASE IF NOT EXISTS smart_marketing_db
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE smart_marketing_db;

-- ── Admin ────────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS admin (
    admin_id   INT          NOT NULL AUTO_INCREMENT,
    username   VARCHAR(50)  NOT NULL UNIQUE,
    password   VARCHAR(255) NOT NULL,
    PRIMARY KEY (admin_id)
);

-- Default credentials → username: admin | password: admin123
INSERT INTO admin (username, password)
VALUES ('admin', 'admin123')
ON DUPLICATE KEY UPDATE admin_id = admin_id;

-- ── Customers ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS customers (
    customer_id    INT           NOT NULL AUTO_INCREMENT,
    customer_name  VARCHAR(100)  NOT NULL,
    email          VARCHAR(100)  NOT NULL,
    phone          VARCHAR(15),
    city           VARCHAR(100),
    customer_type  VARCHAR(50)   DEFAULT 'Regular',
    created_at     TIMESTAMP     DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_id)
);

-- ── Campaigns ────────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS campaigns (
    campaign_id    INT            NOT NULL AUTO_INCREMENT,
    campaign_name  VARCHAR(150)   NOT NULL,
    campaign_type  VARCHAR(50),
    description    TEXT,
    budget         DECIMAL(10,2)  DEFAULT 0.00,
    start_date     DATE,
    end_date       DATE,
    status         VARCHAR(30)    DEFAULT 'Planned',
    created_at     TIMESTAMP      DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (campaign_id)
);

-- ── Engagement ───────────────────────────────────────────────
CREATE TABLE IF NOT EXISTS engagement (
    engagement_id      INT         NOT NULL AUTO_INCREMENT,
    customer_id        INT         NOT NULL,
    campaign_id        INT         NOT NULL,
    interaction_type   VARCHAR(50),
    interaction_date   TIMESTAMP   DEFAULT CURRENT_TIMESTAMP,
    conversion_status  VARCHAR(30),
    PRIMARY KEY (engagement_id),
    FOREIGN KEY (customer_id) REFERENCES customers(customer_id) ON DELETE CASCADE,
    FOREIGN KEY (campaign_id) REFERENCES campaigns(campaign_id) ON DELETE CASCADE
);

-- ── Sample seed data (optional) ──────────────────────────────
INSERT INTO customers (customer_name, email, phone, city, customer_type) VALUES
('Alice Johnson',  'alice@example.com',  '9876543210', 'Mumbai',    'Premium'),
('Bob Smith',      'bob@example.com',    '8765432109', 'Delhi',     'Regular'),
('Carol Williams', 'carol@example.com',  '7654321098', 'Bangalore', 'New');

INSERT INTO campaigns (campaign_name, campaign_type, description, budget, start_date, end_date, status) VALUES
('Summer Sale 2024',    'Email',         'Seasonal email campaign for summer products.',   50000.00, '2024-06-01', '2024-06-30', 'Completed'),
('Diwali Offer 2024',   'Social Media',  'Festive discounts via social media channels.',  120000.00, '2024-10-15', '2024-11-15', 'Active'),
('New Year Promo 2025', 'SMS',           'SMS blast for New Year special offers.',         30000.00, '2024-12-25', '2025-01-05', 'Planned');

