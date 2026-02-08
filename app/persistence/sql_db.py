import sqlite3
from pathlib import Path

class SQLiteDB:
    def __init__(self, path: str | Path):
        self.path = str(path)
        self.conn = sqlite3.connect(self.path)
        self.conn.row_factory = sqlite3.Row

    def execute(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        self.conn.commit()
        return cur.lastrowid

    def query(self, sql, params=()):
        cur = self.conn.execute(sql, params)
        rows = cur.fetchall()
        cur.close()
        return rows

    def executemany(self, sql: str, seq):
        self.conn.executemany(sql, seq)
        self.conn.commit()

    def executescript(self, sql: str):
        self.conn.executescript(sql)
        self.conn.commit()
        
    def close(self):
        if self.conn:
            self.conn.close()
            self.conn = None

# ------------------------------------------------------------
# Legacy compatibility adapter
# ------------------------------------------------------------

class QueryContext:
    """
    Backward-compatible query context.
    Wraps SQLiteDB for legacy services.
    """

    def __init__(self, db):
        self.db = db

    def execute(self, *args, **kwargs):
        return self.db.execute(*args, **kwargs)

    def fetchone(self, *args, **kwargs):
        return self.db.fetchone(*args, **kwargs)

    def fetchall(self, *args, **kwargs):
        return self.db.fetchall(*args, **kwargs)
