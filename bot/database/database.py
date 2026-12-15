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

def cancel_consultation(consultation_id):
    connection = get_connection()
    try:
        connection.execute(
            """
            UPDATE consultations
            SET status = 'cancelled',
                finished_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'active'
            """,
            (consultation_id,)
        )
        connection.commit()
    finally:
        connection.close()

def finish_consultation(consultation_id, status):
    if status not in ("completed", "unresolved"):
        raise ValueError("Недопустимый статус консультации")

    connection = get_connection()
    try:
        connection.execute(
            """
            UPDATE consultations
            SET status = ?,
                finished_at = CURRENT_TIMESTAMP
            WHERE id = ? AND status = 'active'
            """,
            (status, consultation_id)
        )
        connection.commit()
    finally:
        connection.close()

def get_statistics():
    connection = get_connection()

    try:
        row = connection.execute("""
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled
            FROM consultations
        """).fetchone()

        total = row["total"]
        completed = row["completed"]
        cancelled = row["cancelled"]

        counted = total - cancelled

        success_rate = (
            round(completed / counted * 100, 1)
            if counted > 0 else 0
        )

        return {
            "total": total,
            "completed": completed,
            "cancelled": cancelled,
            "success_rate": success_rate
        }

    finally:
        connection.close()

