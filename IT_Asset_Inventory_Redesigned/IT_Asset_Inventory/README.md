# IT Asset & Computer Peripheral Inventory System

Desktop application for IT administrators to register hardware, assign it to employees, track warranties
and repairs, and export reports.  **Python + Tkinter/ttk + SQLite + Matplotlib.**

## 1. Setup (Windows, VS Code)

```
cd IT_Asset_Inventory
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

On Ubuntu: `sudo apt install python3-tk`, then `source venv/bin/activate` instead of the activate line above.

## 2. Login

| Username | Password |
|----------|----------|
| admin    | admin123 |

Passwords are stored as salted PBKDF2-SHA256 hashes. The database file `it_asset_inventory.db` is created
automatically on first run and filled with sample data (23 assets, 10 employees, 6 departments, 8 brands).
To start with an empty database, delete `it_asset_inventory.db` and set `load_sample=False` in `main.py`
(`initialize_database(load_sample=False)`).  To reset to sample data, just delete the `.db` file and run again.

## 3. Modules

| Sidebar page | What it does |
|---|---|
| Dashboard | 6 KPI cards (total, active, available, under repair, expired warranty, expiring in 30 days) + 3 charts |
| Assets | Add / update / delete (with confirmation), search by Asset ID / Tag / Serial, department & status filters, assign, manage brands |
| Employees | Employee CRUD, view details (assets held), department management tab |
| Assignments | Assign, return, full assignment history |
| Maintenance | Register repairs, update status, costs, history (asset status syncs automatically) |
| Warranty | Expired (red) and expiring within 30 days (yellow), days-left column, filters |
| Reports | Inventory, employee-wise, department-wise, maintenance; export to CSV and Excel |

## 4. Folder structure

```
IT_Asset_Inventory/
├── main.py                    entry point, sidebar navigation
├── requirements.txt
├── sample_data.sql            sample records (loaded automatically on first run)
├── database/   db_connection.py  schema.sql
├── authentication/  login.py
├── modules/    dashboard.py asset_management.py employee_management.py assignment.py
│               maintenance.py warranty.py reports.py
├── utils/      theme.py validators.py lookup.py
├── tests/      test_database.py   (17 automated tests)
├── assets/images/   exports/
```

## 5. Business rules implemented

* Asset Tag and Serial Number are unique (checked in the UI and enforced by the database).
* Dates must be `YYYY-MM-DD`; warranty expiry cannot be before purchase date.
* Assigning an asset sets it to *Active*; returning it sets it to *Available*; history is kept in `asset_assignments`.
* Setting an asset to *Available* or *Retired* releases it from its employee.
* A repair request sets the asset to *In Repair*; when all its repairs are *Completed* it returns to *Active*/*Available*.
* An employee who still holds assets (or has assignment history) cannot be deleted; a department/brand in use cannot be deleted.
* All SQL uses parameters (`?`); foreign keys are switched on for every connection.

## 6. Run the tests

```
python -m unittest discover -s tests -v
```

## 7. Troubleshooting

| Problem | Fix |
|---|---|
| `No module named tkinter` | Reinstall Python (Windows) or `sudo apt install python3-tk` (Ubuntu) |
| `No module named matplotlib / openpyxl` | Activate the venv, then `pip install -r requirements.txt` |
| Login always fails after editing the DB | Delete `it_asset_inventory.db` and run again to recreate `admin / admin123` |
| Excel export fails | Close the file if it is open in Excel, then export again |

# PYTHON-MINI-PROJECT1
