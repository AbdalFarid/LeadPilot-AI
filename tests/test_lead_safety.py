
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import db_manager
from mcp_server.server import (
    update_existing_lead,
    delete_existing_lead
)


class TestLeadSafety(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary database.
        self.temp_dir = tempfile.TemporaryDirectory()

        self.test_db_path = (
            Path(self.temp_dir.name) / "test_leadpilot.db"
        )

        # Redirect database operations to the temporary database.
        self.db_patcher = patch.object(
            db_manager,
            "DB_PATH",
            self.test_db_path
        )
        self.db_patcher.start()

        db_manager.initialize_database()

        # Insert two temporary test leads.
        connection = sqlite3.connect(self.test_db_path)

        connection.executemany("""
            INSERT INTO leads (
                id, name, company, role, budget,
                timeline, message, score, category,
                reasoning, next_action
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [
            (
                101, "Safety Test A", "Test Company A",
                "Developer", "$1000", "2 weeks",
                "Test message A", 80, "HOT",
                "Test reasoning A", "Contact A"
            ),
            (
                102, "Safety Test B", "Test Company B",
                "Designer", "$2000", "1 month",
                "Test message B", 60, "WARM",
                "Test reasoning B", "Contact B"
            )
        ])

        connection.commit()
        connection.close()

    def tearDown(self):
        # Restore the original production database path.
        self.db_patcher.stop()

        # Delete the temporary database and folder.
        self.temp_dir.cleanup()

    def get_lead(self, lead_id):
        connection = sqlite3.connect(self.test_db_path)

        row = connection.execute(
            "SELECT * FROM leads WHERE id = ?",
            (lead_id,)
        ).fetchone()

        connection.close()
        return row

    def test_update_without_approval_is_rejected(self):
        response = json.loads(
            update_existing_lead(
                101,
                role="Unauthorized Role"
            )
        )

        self.assertEqual(
            self.get_lead(101)[3],
            "Developer"
        )

    def test_delete_without_approval_is_rejected(self):
        response = json.loads(
            delete_existing_lead(101)
        )

        self.assertTrue(response["approval_required"])

        self.assertIsNotNone(self.get_lead(101))
        self.assertIsNotNone(self.get_lead(102))

    def test_approved_update_changes_only_target_lead(self):
        response = json.loads(
            update_existing_lead(
                101,
                role="Senior Developer",
                user_approved=True
            )
        )

        self.assertTrue(response["success"])

        self.assertEqual(
            self.get_lead(101)[3],
            "Senior Developer"
        )

        self.assertEqual(
            self.get_lead(102)[3],
            "Designer"
        )

    def test_approved_delete_removes_only_target_lead(self):
        response = json.loads(
            delete_existing_lead(
                101,
                user_approved=True
            )
        )

        self.assertTrue(response["success"])

        self.assertIsNone(self.get_lead(101))
        self.assertIsNotNone(self.get_lead(102))


if __name__ == "__main__":
    unittest.main(verbosity=2)
