
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent / "leadpilot.db"


def get_connection():
    return sqlite3.connect(DB_PATH)


def initialize_database():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            company TEXT,
            role TEXT,
            budget TEXT,
            timeline TEXT,
            message TEXT,
            score INTEGER,
            category TEXT,
            reasoning TEXT,
            next_action TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )

    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS activity_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            action TEXT NOT NULL,
            lead_id INTEGER,
            lead_name TEXT NOT NULL,
            details TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    connection.commit()
    connection.close()
    print("LeadPilot database initialized successfully!", file=sys.stderr)


def find_duplicate_lead(name, company):
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("""
        SELECT id, name, company
        FROM leads
        WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
        AND LOWER(TRIM(COALESCE(company, ''))) =
            LOWER(TRIM(COALESCE(?, '')))
        LIMIT 1
    """, (name, company))

    duplicate = cursor.fetchone()
    connection.close()
    return duplicate


def save_lead(lead, analysis):
    name = lead.get("name", "Unknown").strip()
    company = lead.get("company", "Unknown").strip()

    duplicate = find_duplicate_lead(name, company)

    if duplicate:
        raise ValueError(
            f"Duplicate lead detected! {duplicate[1]} "
            f"from {duplicate[2]} already exists "
            f"with Lead ID: {duplicate[0]}."
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO leads (
                name, company, role, budget, timeline,
                message, score, category, reasoning, next_action
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            name,
            company,
            lead.get("role", "Unknown"),
            lead.get("budget", "Unknown"),
            lead.get("timeline", "Unknown"),
            lead.get("message", ""),
            analysis.score,
            analysis.category,
            analysis.reasoning,
            analysis.next_action
        ))

        lead_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO activity_log (
                action, lead_id, lead_name, details
            )
            VALUES (?, ?, ?, ?)
        """, (
            "created",
            lead_id,
            name,
            "New lead added to the pipeline."
        ))

        connection.commit()

        print(f"Lead saved successfully! Lead ID: {lead_id}")
        return lead_id

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()

def update_lead(lead_id, **updates):
    allowed_fields = {
        "name", "company", "role",
        "budget", "timeline", "message"
    }

    if not updates:
        raise ValueError("No information provided to update.")

    invalid_fields = set(updates) - allowed_fields

    if invalid_fields:
        raise ValueError(f"Invalid fields: {invalid_fields}")

    if "name" in updates:
        if not isinstance(updates["name"], str) or not updates["name"].strip():
            raise ValueError("Lead name cannot be empty.")
        updates["name"] = updates["name"].strip()

    if "company" in updates and updates["company"] is not None:
        updates["company"] = updates["company"].strip()

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id, name, company FROM leads WHERE id = ?",
            (lead_id,)
        )
        existing = cursor.fetchone()

        if existing is None:
            return False

        new_name = updates.get("name", existing[1])
        new_company = updates.get("company", existing[2] or "")

        cursor.execute("""
            SELECT id FROM leads
            WHERE LOWER(TRIM(name)) = LOWER(TRIM(?))
            AND LOWER(TRIM(COALESCE(company, ''))) =
                LOWER(TRIM(COALESCE(?, '')))
            AND id != ?
            LIMIT 1
        """, (new_name, new_company, lead_id))

        if cursor.fetchone():
            raise ValueError("Another lead with this name and company already exists.")

        fields = list(updates.keys())
        assignments = ", ".join(f"{field} = ?" for field in fields)
        values = [updates[field] for field in fields]
        values.append(lead_id)

        cursor.execute(
            f"UPDATE leads SET {assignments} WHERE id = ?",
            values
        )
        if cursor.rowcount > 0:

            cursor.execute("""
                INSERT INTO activity_log (
                    action, lead_id, lead_name, details
                )
                VALUES (?, ?, ?, ?)
            """, (
                "updated",
                lead_id,
                new_name,
                "Updated fields: " + ", ".join(fields)
            ))

            connection.commit()
            return True

        return False

    finally:
        connection.close()


def delete_lead(lead_id):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # Retrieve the lead name before deletion
        cursor.execute(
            "SELECT name FROM leads WHERE id = ?",
            (lead_id,)
        )
        existing = cursor.fetchone()

        if existing is None:
            return False

        lead_name = existing[0]

        # Delete the lead
        cursor.execute(
            "DELETE FROM leads WHERE id = ?",
            (lead_id,)
        )

        if cursor.rowcount > 0:

            # Preserve deletion history
            cursor.execute("""
                INSERT INTO activity_log (
                    action, lead_id, lead_name, details
                )
                VALUES (?, ?, ?, ?)
            """, (
                "deleted",
                lead_id,
                lead_name,
                "Lead removed from the pipeline."
            ))

            connection.commit()
            return True

        return False

    finally:
        connection.close()


def get_all_leads():
    connection = get_connection()
    cursor = connection.cursor()

    cursor.execute("SELECT * FROM leads ORDER BY id DESC")
    leads = cursor.fetchall()

    connection.close()
    return leads
def get_recent_activity(limit=100):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                action,
                lead_id,
                lead_name,
                details,
                created_at
            FROM activity_log
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))

        return cursor.fetchall()

    finally:
        connection.close()

if __name__ == "__main__":
    initialize_database()
