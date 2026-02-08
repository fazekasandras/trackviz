# core/note_length_engine.py

def apply_note_length_engine(track):
    tick_time = track.tick_time_map

    events = sorted(
        track.get_events(),
        key=lambda e: (e.note_start_tick, e.channel)
    )

    active_note = {}  # channel -> EventTable

    for ev in events:
        ch = ev.channel

        # ---------- NOTE ON ----------
        if ev.note_raw is not None and 1 <= ev.note_raw <= 120:
            if ch in active_note:
                prev = active_note[ch]
                _close_note(prev, ev.note_start_tick, tick_time, "note_on")

            active_note[ch] = ev
            continue

        # ---------- KEY OFF ----------
        if ev.is_keyoff:
            if ch in active_note:
                prev = active_note.pop(ch)
                _close_note(prev, ev.note_start_tick, tick_time, "keyoff")

        # ---------- CUT ----------
        if ev.is_cut:
            if ch in active_note:
                prev = active_note.pop(ch)
                _close_note(prev, ev.note_start_tick, tick_time, "cut")

    # ---------- TRACK END ----------
    end_tick = max(tick_time.keys())
    end_sec = tick_time[end_tick]

    for prev in active_note.values():
        prev.note_end_tick = end_tick
        prev.note_end_seconds = end_sec
        prev.note_length_tick = end_tick - prev.note_start_tick
        prev.note_length_seconds = end_sec - prev.note_start_seconds
        prev.note_end_reason = "pattern_end"
