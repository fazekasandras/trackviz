# core/row_iterator_sql.py
from trackviz.app.persistence.sql_db import SQLiteDB

def iter_rows_sql(db: SQLiteDB, track_id: int):
    """
    SQL alapú sor-iterátor.
    Generátor: (order_idx, pattern_idx, row_idx, events_on_row)
    """
    # Először lekérjük az order listát
    track_row = db.query("SELECT order_list FROM track WHERE track_id = ?", (track_id,))
    if not track_row:
        return
    # order_list feltételezhetően JSON / CSV
    import json
    order_list = json.loads(track_row[0]["order_list"])

    for order_idx, pat_idx in enumerate(order_list):
        if pat_idx == 255:
            continue

        # hány row van az adott pattern-ben?
        row_count_row = db.query("SELECT rows FROM pattern WHERE pattern_id = ?", (pat_idx,))
        rows = row_count_row[0]["rows"] if row_count_row else 0

        for row_idx in range(rows):
            events = db.query("""
                SELECT * FROM event
                WHERE track_id = ? AND pattern_order = ? AND row = ?
            """, (track_id, order_idx, row_idx))
            yield order_idx, pat_idx, row_idx, events
