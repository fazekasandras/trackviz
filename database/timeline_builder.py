# database/timeline_builder.py
class TimelineBuilder:
    def __init__(self, db, openmpt):
        self.db = db
        self.openmpt = openmpt

    def build(self, track_id: int):
        tempo_events = self._load_tempo_events(track_id)
        events = self._load_events(track_id)

        # ───── PlaybackSequenceBuilder segítségével a valós sorrend ─────
        psb = PlaybackSequenceBuilder(self.openmpt)
        playback_sequence = psb.build()

        # ───── Tempo map ─────
        tempo_map = {
            te["global_row"]: (te["bpm"], te["speed"])
            for te in tempo_events
        }

        current_bpm = 125
        current_speed = 6
        current_time = 0.0

        # ───── Rendezés: global_row → események ─────
        events_by_row = {}
        for ev in events:
            events_by_row.setdefault(ev["global_row"], []).append(ev)

        updates = []

        # ───── Per-row idő számítása ─────
        for global_row in playback_sequence:
            if global_row in tempo_map:
                current_bpm, current_speed = tempo_map[global_row]

            tick_duration = 2.5 / current_bpm
            row_duration = tick_duration * current_speed

            for ev in events_by_row.get(global_row, []):
                updates.append((current_time, ev["event_id"]))

            current_time += row_duration

        # ───── DB update ─────
        self._commit_event_times(updates)
        print(f"[TimelineBuilder] Updated {len(updates)} event times.")

    # -------------------------
    def _load_tempo_events(self, track_id):
        return self.db.query("""
            SELECT global_row, bpm, speed
            FROM tempo_event
            WHERE track_id = ?
            ORDER BY global_row
        """, (track_id,))

    def _load_events(self, track_id):
        return self.db.query("""
            SELECT event_id, global_row
            FROM event
            WHERE track_id = ?
        """, (track_id,))

    def _commit_event_times(self, updates):
        self.db.conn.executemany("""
            UPDATE event
            SET time_seconds = ?
            WHERE event_id = ?
        """, updates)
        self.db.conn.commit()
				
class PlaybackSequenceBuilder:
    """
    IT playback szimulátor.
    Kimenet: global_row lista a tényleges lejátszási sorrendben.
    """

    def __init__(self, openmpt):
        self.openmpt = openmpt

    def build(self, max_steps=200000):
        order_list = self.openmpt.get_order_list()
        num_channels = self.openmpt.get_num_channels()

        sequence = []

        order_idx = 0
        row = 0
        global_row = 0

        loop_stack = {}   # row -> loop count

        steps = 0

        while order_idx < len(order_list):
            if steps > max_steps:
                print("[WARN] PlaybackSequenceBuilder: max_steps reached")
                break
            steps += 1

            pat = order_list[order_idx]
            if pat == 255:
                order_idx += 1
                row = 0
                continue

            num_rows = self.openmpt.get_pattern_num_rows(pat)

            if row >= num_rows:
                order_idx += 1
                row = 0
                continue

            # 🔹 aktuális row lejátszása
            sequence.append(global_row)

            jump_to_order = None
            break_to_row = None

            # csak ch0-n nézzük a vezérlő effekteket
            cell = self.openmpt.get_pattern_row_channel(pat, row, 0)

            # ───── Bxx Pattern Jump ─────
            if cell.command == 0x0B:
                jump_to_order = cell.param
                break_to_row = 0

            # ───── Dxx Pattern Break ─────
            elif cell.command == 0x0D:
                jump_to_order = order_idx + 1
                break_to_row = (cell.param >> 4) * 10 + (cell.param & 0x0F)

            # ───── E6x Pattern Loop ─────
            elif cell.command == 0x0E and (cell.param >> 4) == 0x6:
                loop_count = cell.param & 0x0F

                if loop_count == 0:
                    # loop start marker
                    loop_stack[(order_idx, row)] = 0
                else:
                    key = (order_idx, row)
                    count = loop_stack.get(key, 0)

                    if count < loop_count:
                        loop_stack[key] = count + 1
                        # visszaugrunk a legutóbbi loop startre
                        for (o, r) in reversed(loop_stack.keys()):
                            if o == order_idx:
                                row = r
                                break
                        continue

            # ───── Jump végrehajtása ─────
            if jump_to_order is not None:
                order_idx = jump_to_order
                row = break_to_row or 0
                global_row += 1
                continue

            # normál léptetés
            row += 1
            global_row += 1

        return sequence
