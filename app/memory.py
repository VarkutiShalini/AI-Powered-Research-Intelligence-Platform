import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

print("Project Root:", project_root)

import sqlite3
import os

from app.config import BASE_DIR

# ----------------------------------------
# Database Path
# ----------------------------------------

DB_PATH = os.path.join(
    BASE_DIR,
    "database",
    "chat_history.db"
)

# ----------------------------------------
# Create Database
# ----------------------------------------

connection = sqlite3.connect(DB_PATH)

cursor = connection.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS conversation(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role TEXT,
    message TEXT
)
""")

connection.commit()

connection.close()


# ----------------------------------------
# Add Message
# ----------------------------------------

def add_message(role: str, message: str):

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute(
        """
        INSERT INTO conversation(role,message)
        VALUES (?,?)
        """,
        (role, message)
    )

    connection.commit()

    connection.close()


# ----------------------------------------
# Get Messages
# ----------------------------------------

def get_chat_history():

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""
    SELECT role,message
    FROM conversation
    ORDER BY id
    """)

    rows = cursor.fetchall()

    connection.close()

    return rows


# ----------------------------------------
# Clear Memory
# ----------------------------------------

def clear_memory():

    connection = sqlite3.connect(DB_PATH)

    cursor = connection.cursor()

    cursor.execute("""DELETE FROM conversation""")

    connection.commit()

    connection.close()