"""tests/test_database.py - automated checks of the database rules and business logic.
Run from the project folder:  python -m unittest discover -s tests -v
"""
import os
import sqlite3
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from database import db_connection as db  # noqa: E402
from modules import assignment, maintenance  # noqa: E402
from authentication.login import authenticate  # noqa: E402
from utils.validators import parse_date, is_valid_email, to_cost, warranty_state  # noqa: E402
from datetime import date, timedelta  # noqa: E402


class DBTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        db.DB_PATH = os.path.join(self.tmp, "test.db")
        db.initialize_database(db.DB_PATH, load_sample=True)

    def tearDown(self):
        try:
            os.remove(db.DB_PATH)
        except OSError:
            pass


class TestSchemaRules(DBTestCase):
    def test_sample_data_loaded(self):
        self.assertEqual(db.query("SELECT COUNT(*) FROM assets")[0][0], 23)
        self.assertEqual(db.query("SELECT COUNT(*) FROM departments")[0][0], 6)

    def test_duplicate_asset_tag_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO assets (asset_tag,category,model,serial_no,purchase_date,warranty_exp,status,brand_id)"
                       " VALUES ('AST-0001','Laptop','X','NEW-SN','2026-01-01','2027-01-01','Available',1)")

    def test_duplicate_serial_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO assets (asset_tag,category,model,serial_no,purchase_date,warranty_exp,status,brand_id)"
                       " VALUES ('AST-9999','Laptop','X','DL5430-0001','2026-01-01','2027-01-01','Available',1)")

    def test_invalid_status_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("UPDATE assets SET status='Broken' WHERE asset_id=1")

    def test_foreign_key_enforced(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO employees (name,email,department_id) VALUES ('X','x@y.com',999)")

    def test_sql_injection_is_harmless(self):
        rows = db.query("SELECT * FROM assets WHERE asset_tag = ?", ("' OR '1'='1",))
        self.assertEqual(len(rows), 0)

    def test_delete_asset_cascades_history(self):
        db.execute("DELETE FROM assets WHERE asset_id=1")
        self.assertEqual(db.query("SELECT COUNT(*) FROM asset_assignments WHERE asset_id=1")[0][0], 0)
        self.assertEqual(db.query("SELECT COUNT(*) FROM maintenance WHERE asset_id=1")[0][0], 0)


class TestAuthentication(DBTestCase):
    def test_password_is_hashed(self):
        stored = db.query("SELECT password_hash FROM users WHERE username='admin'")[0][0]
        self.assertNotIn("admin123", stored)

    def test_login_ok_and_fail(self):
        self.assertIsNotNone(authenticate("admin", "admin123"))
        self.assertIsNone(authenticate("admin", "wrong"))
        self.assertIsNone(authenticate("nobody", "admin123"))


class TestAssignment(DBTestCase):
    def test_assign_and_history(self):
        aid = db.query("SELECT asset_id FROM assets WHERE asset_tag='AST-0014'")[0][0]
        assignment.assign_asset(aid, 2, "2026-11-01")
        row = db.query("SELECT emp_id, status FROM assets WHERE asset_id=?", (aid,))[0]
        self.assertEqual((row[0], row[1]), (2, "Active"))
        open_rows = db.query("SELECT COUNT(*) FROM asset_assignments WHERE asset_id=? AND return_date IS NULL", (aid,))
        self.assertEqual(open_rows[0][0], 1)

    def test_reassign_closes_previous(self):
        aid = db.query("SELECT asset_id FROM assets WHERE asset_tag='AST-0002'")[0][0]  # held by employee 2
        assignment.assign_asset(aid, 5, "2026-11-10")
        self.assertEqual(db.query("SELECT COUNT(*) FROM asset_assignments WHERE asset_id=?", (aid,))[0][0], 2)
        self.assertEqual(db.query("SELECT COUNT(*) FROM asset_assignments WHERE asset_id=? AND return_date IS NULL",
                                  (aid,))[0][0], 1)

    def test_return_makes_available(self):
        aid = db.query("SELECT asset_id FROM assets WHERE asset_tag='AST-0002'")[0][0]
        assignment.release_asset(aid, "2026-11-12", new_status="Available")
        row = db.query("SELECT emp_id, status FROM assets WHERE asset_id=?", (aid,))[0]
        self.assertEqual((row[0], row[1]), (None, "Available"))


class TestMaintenance(DBTestCase):
    def test_repair_flow_updates_asset_status(self):
        aid = db.query("SELECT asset_id FROM assets WHERE asset_tag='AST-0002'")[0][0]
        conn = db.get_connection()
        with conn:
            conn.execute("INSERT INTO maintenance (asset_id,issue_description,maintenance_date,repair_status,cost)"
                         " VALUES (?,?,?,?,?)", (aid, "Fan noise", "2026-11-15", "Pending", 0))
            maintenance.sync_asset_status(conn, aid)
        self.assertEqual(db.query("SELECT status FROM assets WHERE asset_id=?", (aid,))[0][0], "In Repair")
        with conn:
            conn.execute("UPDATE maintenance SET repair_status='Completed', cost=1200 WHERE asset_id=? AND "
                         "issue_description='Fan noise'", (aid,))
            maintenance.sync_asset_status(conn, aid)
        conn.close()
        self.assertEqual(db.query("SELECT status FROM assets WHERE asset_id=?", (aid,))[0][0], "Active")

    def test_negative_cost_rejected(self):
        with self.assertRaises(sqlite3.IntegrityError):
            db.execute("INSERT INTO maintenance (asset_id,issue_description,maintenance_date,repair_status,cost)"
                       " VALUES (1,'x','2026-01-01','Pending',-5)")


class TestValidators(unittest.TestCase):
    def test_dates(self):
        self.assertIsNotNone(parse_date("2026-02-28"))
        self.assertIsNone(parse_date("2026-02-30"))
        self.assertIsNone(parse_date("28/02/2026"))

    def test_email_and_cost(self):
        self.assertTrue(is_valid_email("a@b.com"))
        self.assertFalse(is_valid_email("a@b"))
        self.assertEqual(to_cost("12.5"), 12.5)
        self.assertIsNone(to_cost("-1"))
        self.assertIsNone(to_cost("abc"))

    def test_warranty_state(self):
        today = date(2026, 11, 18)
        self.assertEqual(warranty_state((today - timedelta(days=1)).isoformat(), today), "expired")
        self.assertEqual(warranty_state((today + timedelta(days=30)).isoformat(), today), "soon")
        self.assertEqual(warranty_state((today + timedelta(days=31)).isoformat(), today), "ok")


if __name__ == "__main__":
    unittest.main()
