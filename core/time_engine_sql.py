# core/time_engine_sql.py

from trackviz.app.persistence.sql_db import SQLiteDB


def apply_time_engine_sql(db: SQLiteDB, track_id: int):
    """
    SQL-alapú time engine.
    Libopenmpt / IT effect logika alapján számolja a time_seconds értékeket.
    """

    track_row = db.query(
        "SELECT bpm, speed FROM track WHERE track_id = ?",
        (track_id,)
    )
    if not track_row:
        return

    bpm = track_row[0]["bpm"] or 125
    speed = track_row[0]["speed"] or 6
    global_vol = 128

    def tick_time():
        return 2.5 / bpm

    time_cursor = 0.0
    global_tick = 0

    # loop state (E6x)
    loop_start_row = None
    loop_remaining = 0
    loop_pattern = None

    visited = set()

    # 🔑 EVENTEK SORRENDBEN
    events = db.query("""
        SELECT *
        FROM event
        WHERE track_id = ?
        ORDER BY pattern_order, row, channel
    """, (track_id,))

    # (pattern_order, row) → eventek
    rows = {}
    for ev in events:
        key = (ev["pattern_order"], ev["row"])
        rows.setdefault(key, []).append(ev)

    row_keys = sorted(rows.keys())
    i = 0

    while i < len(row_keys):
        order_idx, row_idx = row_keys[i]
        evs = rows[(order_idx, row_idx)]

        guard_key = (order_idx, row_idx, loop_remaining)
        if guard_key in visited:
            break
        visited.add(guard_key)

        # row start time
        for ev in evs:
            db.execute(
                "UPDATE event SET time_seconds = ? WHERE event_id = ?",
                (time_cursor, ev["event_id"])
            )

        jump_to = None

        for ev in evs:
            fx = ev["effect_raw"]
            prm = ev["effect_param_raw"]

            if fx is None:
                continue

            # Fxx – set speed / tempo
            if fx == 0x0F:
                if 1 <= prm <= 31:
                    speed = prm
                elif prm >= 32:
                    bpm = prm

            # Txx – tempo slide
            elif fx == 0x14:
                hi, lo = prm >> 4, prm & 0x0F
                if hi == 0 and lo > 0:
                    bpm -= lo
                elif lo == 0 and hi > 0:
                    bpm += hi

            # Axx – global volume slide
            elif fx == 0x0A:
                hi, lo = prm >> 4, prm & 0x0F
                if hi == 0 and lo > 0:
                    global_vol = max(0, global_vol - lo)
                elif lo == 0 and hi > 0:
                    global_vol = min(128, global_vol + hi)

            # Vxx – set global volume
            elif fx == 0x16:
                global_vol = max(0, min(128, prm))

            # Bxx – pattern jump
            elif fx == 0x02:
                jump_to = ("order", prm)

            # Cxx – pattern break
            elif fx == 0x03:
                jump_to = ("break", prm)

            # Exx – extended
            elif fx == 0x0E:
                sub = prm >> 4
                val = prm & 0x0F

                # E60 / E6x – pattern loop
                if sub == 0x06:
                    if val == 0:
                        loop_start_row = row_idx
                        loop_pattern = order_idx
                    else:
                        if loop_start_row is not None and loop_pattern == order_idx:
                            if loop_remaining == 0:
                                loop_remaining = val
                            if loop_remaining > 0:
                                loop_remaining -= 1
                                jump_to = ("row", loop_start_row)

        # advance time
        for _ in range(speed):
            time_cursor += tick_time()
            global_tick += 1

        # jump handling
        if jump_to:
            kind, val = jump_to
            if kind == "order":
                i = next(
                    (idx for idx, k in enumerate(row_keys) if k[0] == val),
                    i + 1
                )
            elif kind == "break":
                i = next(
                    (idx for idx, k in enumerate(row_keys)
                     if k[0] == order_idx + 1 and k[1] == val),
                    i + 1
                )
            elif kind == "row":
                i = next(
                    (idx for idx, k in enumerate(row_keys)
                     if k == (order_idx, val)),
                    i + 1
                )
            continue

        i += 1

    # track duration
    db.execute(
        "UPDATE track SET duration_estimate_s = ? WHERE track_id = ?",
        (time_cursor, track_id)
    )
