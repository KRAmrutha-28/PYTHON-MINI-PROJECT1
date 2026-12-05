-- IT Asset & Computer Peripheral Inventory System : database schema (SQLite)
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    department_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS brands (
    brand_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    brand_name TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS employees (
    emp_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    department_id INTEGER NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(department_id)
);

CREATE TABLE IF NOT EXISTS assets (
    asset_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_tag     TEXT NOT NULL UNIQUE,
    category      TEXT NOT NULL,
    model         TEXT NOT NULL,
    serial_no     TEXT NOT NULL UNIQUE,
    purchase_date TEXT NOT NULL,
    warranty_exp  TEXT NOT NULL,
    status        TEXT NOT NULL DEFAULT 'Available'
                  CHECK (status IN ('Active','In Repair','Available','Retired')),
    brand_id      INTEGER NOT NULL,
    emp_id        INTEGER,
    FOREIGN KEY (brand_id) REFERENCES brands(brand_id),
    FOREIGN KEY (emp_id)   REFERENCES employees(emp_id)
);

CREATE TABLE IF NOT EXISTS asset_assignments (
    assignment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id      INTEGER NOT NULL,
    emp_id        INTEGER NOT NULL,
    assigned_date TEXT NOT NULL,
    return_date   TEXT,
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE,
    FOREIGN KEY (emp_id)   REFERENCES employees(emp_id)
);

CREATE TABLE IF NOT EXISTS maintenance (
    maintenance_id    INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_id          INTEGER NOT NULL,
    issue_description TEXT NOT NULL,
    maintenance_date  TEXT NOT NULL,
    repair_status     TEXT NOT NULL DEFAULT 'Pending'
                      CHECK (repair_status IN ('Pending','In Progress','Completed')),
    cost              REAL NOT NULL DEFAULT 0 CHECK (cost >= 0),
    FOREIGN KEY (asset_id) REFERENCES assets(asset_id) ON DELETE CASCADE
);

-- administrator login (passwords are stored as salted PBKDF2 hashes, never plain text)
CREATE TABLE IF NOT EXISTS users (
    user_id       INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    full_name     TEXT
);

CREATE INDEX IF NOT EXISTS idx_assets_status ON assets(status);
CREATE INDEX IF NOT EXISTS idx_assets_emp    ON assets(emp_id);
CREATE INDEX IF NOT EXISTS idx_assign_asset  ON asset_assignments(asset_id);
CREATE INDEX IF NOT EXISTS idx_maint_asset   ON maintenance(asset_id);
