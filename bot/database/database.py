import sqlite3


DB_PATH = "bot/database/bot_data.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection
def init_db():
    connection = get_connection()

    connection.execute("""
        CREATE TABLE IF NOT EXISTS consultations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            category TEXT,
            problem_description TEXT,
            status TEXT DEFAULT 'active',
            started_at TEXT DEFAULT CURRENT_TIMESTAMP,
            finished_at TEXT
        )
    """)

    connection.commit()
    connection.close()
def save_consultation(user_id, category, problem_description):
    connection = get_connection()

    try:
        cursor = connection.execute(
            """
            INSERT INTO consultations (
                user_id,
                category,
                problem_description
            )
            VALUES (?, ?, ?)
            """,
            (user_id, category, problem_description)
        )

        connection.commit()
        return cursor.lastrowid

    finally:
        connection.close()