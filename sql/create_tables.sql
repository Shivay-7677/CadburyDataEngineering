-- =====================================================================
-- create_tables.sql
-- Creates the 12 tables of cadbury_data_engineering_db.
-- The ETL pipeline (load_service.py) runs this file automatically.
-- "IF NOT EXISTS" makes it safe to run again and again.
--
-- Valid tables      : real data types + PRIMARY KEY + FOREIGN KEY
-- Rejected tables   : every source column is VARCHAR, so wrong values
--                     like "-50" or "abc" can still be stored as they were
-- =====================================================================

CREATE DATABASE IF NOT EXISTS cadbury_data_engineering_db;
USE cadbury_data_engineering_db;

-- ---------------------------------------------------------------------
-- 1. Valid master and transaction tables
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS products (
    product_id              VARCHAR(10)    PRIMARY KEY,
    product_name            VARCHAR(100)   NOT NULL,
    category                VARCHAR(50),
    weight_grams            INT,
    cost_price              DECIMAL(10,2),
    selling_price           DECIMAL(10,2),
    manufacturing_location  VARCHAR(100),
    status                  VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS retailers (
    retailer_id        VARCHAR(10)    PRIMARY KEY,
    retailer_name      VARCHAR(100)   NOT NULL,
    retailer_type      VARCHAR(30),
    city               VARCHAR(50),
    state              VARCHAR(50),
    region             VARCHAR(10),
    contact_number     VARCHAR(15),
    registration_date  DATE,
    status             VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS sales (
    sales_id             VARCHAR(15)    PRIMARY KEY,
    product_id           VARCHAR(10)    NOT NULL,
    retailer_id          VARCHAR(10)    NOT NULL,
    sales_date           DATE,
    quantity             INT,
    unit_price           DECIMAL(10,2),
    discount_percentage  DECIMAL(5,2),
    payment_mode         VARCHAR(20),
    payment_status       VARCHAR(20),
    FOREIGN KEY (product_id)  REFERENCES products(product_id),
    FOREIGN KEY (retailer_id) REFERENCES retailers(retailer_id)
);

CREATE TABLE IF NOT EXISTS inventory (
    inventory_id      VARCHAR(15)    PRIMARY KEY,
    product_id        VARCHAR(10)    NOT NULL,
    warehouse_name    VARCHAR(100),
    warehouse_city    VARCHAR(50),
    opening_stock     INT,
    received_stock    INT,
    dispatched_stock  INT,
    damaged_stock     INT,
    reorder_level     INT,
    last_updated      DATE,
    FOREIGN KEY (product_id) REFERENCES products(product_id)
);

-- ---------------------------------------------------------------------
-- 2. Consolidated (enriched) tables
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS consolidated_sales (
    sales_id         VARCHAR(15)    PRIMARY KEY,
    product_id       VARCHAR(10),
    product_name     VARCHAR(100),
    category         VARCHAR(50),
    retailer_id      VARCHAR(10),
    retailer_name    VARCHAR(100),
    city             VARCHAR(50),
    state            VARCHAR(50),
    region           VARCHAR(10),
    sales_date       DATE,
    quantity         INT,
    unit_price       DECIMAL(10,2),
    cost_price       DECIMAL(10,2),
    gross_amount     DECIMAL(14,2),
    discount_amount  DECIMAL(14,2),
    net_amount       DECIMAL(14,2),
    total_cost       DECIMAL(14,2),
    profit           DECIMAL(14,2),
    profit_margin    DECIMAL(8,2),
    payment_mode     VARCHAR(20),
    payment_status   VARCHAR(20),
    sales_month      INT,
    sales_year       INT,
    sales_quarter    INT,
    sales_year_month VARCHAR(7)
);

CREATE TABLE IF NOT EXISTS consolidated_inventory (
    inventory_id      VARCHAR(15)    PRIMARY KEY,
    product_id        VARCHAR(10),
    product_name      VARCHAR(100),
    category          VARCHAR(50),
    warehouse_name    VARCHAR(100),
    warehouse_city    VARCHAR(50),
    opening_stock     INT,
    received_stock    INT,
    dispatched_stock  INT,
    damaged_stock     INT,
    available_stock   INT,
    closing_stock     INT,
    reorder_level     INT,
    inventory_value   DECIMAL(14,2),
    stock_status      VARCHAR(20)
);

-- ---------------------------------------------------------------------
-- 3. Rejected tables (no business constraints, original text values)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS rejected_products (
    rejected_id             INT AUTO_INCREMENT PRIMARY KEY,
    product_id              VARCHAR(255),
    product_name            VARCHAR(255),
    category                VARCHAR(255),
    weight_grams            VARCHAR(255),
    cost_price              VARCHAR(255),
    selling_price           VARCHAR(255),
    manufacturing_location  VARCHAR(255),
    status                  VARCHAR(255),
    source_file             VARCHAR(50),
    source_row_number       INT,
    record_id               VARCHAR(255),
    rejection_reason        TEXT,
    rejected_at             DATETIME,
    batch_id                VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS rejected_retailers (
    rejected_id        INT AUTO_INCREMENT PRIMARY KEY,
    retailer_id        VARCHAR(255),
    retailer_name      VARCHAR(255),
    retailer_type      VARCHAR(255),
    city               VARCHAR(255),
    state              VARCHAR(255),
    region             VARCHAR(255),
    contact_number     VARCHAR(255),
    registration_date  VARCHAR(255),
    status             VARCHAR(255),
    source_file        VARCHAR(50),
    source_row_number  INT,
    record_id          VARCHAR(255),
    rejection_reason   TEXT,
    rejected_at        DATETIME,
    batch_id           VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS rejected_sales (
    rejected_id          INT AUTO_INCREMENT PRIMARY KEY,
    sales_id             VARCHAR(255),
    product_id           VARCHAR(255),
    retailer_id          VARCHAR(255),
    sales_date           VARCHAR(255),
    quantity             VARCHAR(255),
    unit_price           VARCHAR(255),
    discount_percentage  VARCHAR(255),
    payment_mode         VARCHAR(255),
    payment_status       VARCHAR(255),
    source_file          VARCHAR(50),
    source_row_number    INT,
    record_id            VARCHAR(255),
    rejection_reason     TEXT,
    rejected_at          DATETIME,
    batch_id             VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS rejected_inventory (
    rejected_id        INT AUTO_INCREMENT PRIMARY KEY,
    inventory_id       VARCHAR(255),
    product_id         VARCHAR(255),
    warehouse_name     VARCHAR(255),
    warehouse_city     VARCHAR(255),
    opening_stock      VARCHAR(255),
    received_stock     VARCHAR(255),
    dispatched_stock   VARCHAR(255),
    damaged_stock      VARCHAR(255),
    reorder_level      VARCHAR(255),
    last_updated       VARCHAR(255),
    source_file        VARCHAR(50),
    source_row_number  INT,
    record_id          VARCHAR(255),
    rejection_reason   TEXT,
    rejected_at        DATETIME,
    batch_id           VARCHAR(30)
);

CREATE TABLE IF NOT EXISTS consolidated_rejected_records (
    rejected_id        INT AUTO_INCREMENT PRIMARY KEY,
    source_file        VARCHAR(50),
    source_row_number  INT,
    record_id          VARCHAR(255),
    rejection_reason   TEXT,
    rejected_at        DATETIME,
    batch_id           VARCHAR(30)
);

-- ---------------------------------------------------------------------
-- 4. ETL run history (one row per dataset per run)
-- ---------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS etl_execution_summary (
    summary_id            INT AUTO_INCREMENT PRIMARY KEY,
    batch_id              VARCHAR(30),
    dataset_name          VARCHAR(30),
    extracted_records     INT,
    valid_records         INT,
    rejected_records      INT,
    rejection_percentage  DECIMAL(5,2),
    executed_at           DATETIME
);
