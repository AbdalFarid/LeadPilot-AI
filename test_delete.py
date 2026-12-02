
from database.db_manager import get_connection

connection = get_connection()
cursor = connection.cursor()

cursor.execute(
    """
    INSERT INTO leads (name, company, role)
    VALUES (?, ?, ?)
    """,
    ("Temporary Test Lead", "LeadPilot Testing", "Test Manager")
)

test_id = cursor.lastrowid

connection.commit()
connection.close()

print("Temporary test lead created!")
print("Temporary ID:", test_id)
