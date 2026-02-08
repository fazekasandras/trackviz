# database/track_builder_sql.py
from pathlib import Path
from trackviz.core.libopenmpt_wrapper import Module
from trackviz.core.it_parser import ITParser
from trackviz.app.persistence.sql_db import SQLiteDB
from trackviz.database.timeline_builder import TimelineBuilder


def cell_is_empty(cell) -> bool:
    return (
        cell.note == 0 and
        cell.instrument == 0 and
        cell.volume == 0 and
        cell.command == 0
    )


class TrackBuilderSQL:
    """
    TrackBuilder, amely közvetlenül importál az SQL adatbázisba.
    Optimalizált batch beszúrással.
    """

    BATCH_SIZE = 500  # batch méret az SQLite INSERT-hez

    def __init__(self, db: SQLiteDB):
        self.db = db

    def import_track(self, path: str) -> int:
        path = Path(path)
        ext = path.suffix.lower()
        if ext != ".it":
            raise ValueError(f"Unsupported track format: {ext}")

        raw_data = path.read_bytes()
        openmpt = Module(raw_data)
        parser = ITParser(raw_data)

        print(f"CHANNELS: {openmpt.get_num_channels()}")

        track_id = self._insert_track(path, openmpt)
        self._insert_events(track_id, openmpt, parser)

        # TimelineBuilder futtatása egyszer
        tb = TimelineBuilder(self.db, openmpt)
        tb.build(track_id)
        print(f"[TrackBuilderSQL] TimelineBuilder completed for track_id={track_id}")

        print(f"[TrackBuilderSQL] Import complete → track_id={track_id}")
        return track_id

    def _insert_track(self, path: Path, openmpt: Module) -> int:
        sql = """
        INSERT INTO track (
            name, source_path, format, source, max_channels,
            duration_estimate_s
        ) VALUES (?, ?, ?, ?, ?, ?)
        """
        params = (
            path.stem,
            str(path),
            "it",
            "openmpt",
            openmpt.get_num_channels(),
            openmpt.get_duration_seconds(),
        )
        track_id = self.db.execute(sql, params)
        print(f"[TrackBuilderSQL] Track inserted: id={track_id}")
        return track_id

    def _insert_events(self, track_id: int, openmpt: Module, parser: ITParser):
        tempo_events = []
        global_row = 0
        eid = 0

        sql_event = """
        INSERT INTO event (
            track_id, pattern, row, channel, instrument_raw,
            imp_instrument_raw, instrument_human, note_raw, note_human,
            volume_raw, volume_human, effect_raw, effect_param_raw,
            effect_human, global_row, time_seconds, pattern_order,
            is_note_off, is_keyoff, is_cut
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """

        order_list = openmpt.get_order_list()
        pattern_rows_map = {p: openmpt.get_pattern_num_rows(p) for p in range(openmpt.get_num_patterns())}

        data_events = []

        for order_idx, pat_idx in enumerate(order_list):
            if pat_idx == 255:
                continue

            rows = pattern_rows_map.get(pat_idx, 0)
            for row in range(rows):
                for ch in range(openmpt.get_num_channels()):
                    if ch == 0:
                        cell0 = openmpt.get_pattern_row_channel(pat_idx, row, 0)
                        if cell0.is_tempo_change():
                            current_speed = cell0.param if cell0.param < 32 else 6
                            current_bpm = cell0.param if cell0.param >= 32 else 125
                            tempo_events.append({
                                "global_row": global_row,
                                "bpm": current_bpm,
                                "speed": current_speed,
                                "pattern": pat_idx,
                                "row": row,
                                "order": order_idx
                            })

                    cell = openmpt.get_pattern_row_channel(pat_idx, row, ch)
                    if cell_is_empty(cell):
                        continue

                    ev = {
                        "pattern": pat_idx,
                        "row": row,
                        "channel": ch,
                        "pattern_order": order_idx,
                        "instrument_raw": cell.instrument,
                        "imp_instrument_raw": None,
                        "instrument_human": None,
                        "note_raw": cell.note,
                        "note_human": None,
                        "volume_raw": cell.volume,
                        "volume_human": None,
                        "effect_raw": cell.command,
                        "effect_param_raw": cell.param,
                        "effect_human": None,
                        "global_row": global_row,
                        "time_seconds": None,
                        "is_note_off": (cell.note == 255),
                        "is_keyoff": (cell.note == 254),
                        "is_cut": False
                    }

                    parser.apply_music_logic(ev)

                    data_events.append((
                        track_id,
                        ev["pattern"],
                        ev["row"],
                        ev["channel"],
                        ev["instrument_raw"],
                        ev["imp_instrument_raw"],
                        ev["instrument_human"],
                        ev["note_raw"],
                        ev["note_human"],
                        ev["volume_raw"],
                        ev["volume_human"],
                        ev["effect_raw"],
                        ev["effect_param_raw"],
                        ev["effect_human"],
                        ev["global_row"],
                        ev["time_seconds"],
                        ev["pattern_order"],
                        ev["is_note_off"],
                        ev["is_keyoff"],
                        ev["is_cut"]
                    ))
                    eid += 1
                global_row += 1

                # Batch INSERT
                if len(data_events) >= self.BATCH_SIZE:
                    self.db.conn.executemany(sql_event, data_events)
                    self.db.conn.commit()
                    data_events.clear()

        # Maradék beszúrása
        if data_events:
            self.db.conn.executemany(sql_event, data_events)
            self.db.conn.commit()
            data_events.clear()

        print(f"[TrackBuilderSQL] {eid} events inserted.")

        # Tempo event-ek batch beszúrása
        if tempo_events:
            sql_tempo = """
            INSERT INTO tempo_event (
                track_id, global_row, bpm, speed, pattern, row, pattern_order
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """
            data_tempo = [
                (
                    track_id,
                    te["global_row"],
                    te["bpm"],
                    te["speed"],
                    te["pattern"],
                    te["row"],
                    te["order"]
                )
                for te in tempo_events
            ]
            # Batch beszúrás
            for i in range(0, len(data_tempo), self.BATCH_SIZE):
                self.db.conn.executemany(sql_tempo, data_tempo[i:i+self.BATCH_SIZE])
                self.db.conn.commit()

            print(f"[TrackBuilderSQL] {len(tempo_events)} tempo events inserted.")
