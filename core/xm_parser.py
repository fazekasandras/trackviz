# core/xm_parser.py
"""
Minimal XM parser that matches the event schema used by mod_parser and it_parser.
Focus:
 - header
 - order list
 - pattern headers
 - basic pattern cell decoding
"""

import struct
import json
from pathlib import Path

NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]

def note_name(n):
    if n == 0:
        return None
    n -= 1
    return f"{NOTE_NAMES[n % 12]}{n // 12}"

def parse_xm(path):
    p = Path(path)
    data = p.read_bytes()

    if data[0:17] != b"Extended Module: ":
        raise ValueError("Not a valid XM file")

    song_name = data[17:37].rstrip(b'\x00').decode('latin1')
    header_size = struct.unpack_from("<I", data, 60)[0]
    song_length = struct.unpack_from("<H", data, 64)[0]
    num_patterns = struct.unpack_from("<H", data, 70)[0]
    num_channels = struct.unpack_from("<H", data, 68)[0]

    order_list = list(data[80:80+song_length])

    offset = 60 + header_size
    pattern_offsets = []

    for _ in range(num_patterns):
        pat_header_len = struct.unpack_from("<I", data, offset)[0]
        rows = struct.unpack_from("<H", data, offset + 5)[0]
        packed_size = struct.unpack_from("<H", data, offset + 7)[0]

        pattern_offsets.append((offset, rows, packed_size))
        offset += pat_header_len + packed_size

    events = []

    for order_idx, pat_idx in enumerate(order_list):
        if pat_idx >= len(pattern_offsets):
            continue

        pat_ofs, rows, packed_size = pattern_offsets[pat_idx]
        pos = pat_ofs + struct.unpack_from("<I", data, pat_ofs)[0]

        for row in range(rows):
            for ch in range(num_channels):
                b = data[pos]
                pos += 1

                if b & 0x80:
                    note = data[pos] if b & 0x01 else 0
                    ins  = data[pos+1] if b & 0x02 else 0
                    vol  = data[pos+2] if b & 0x04 else 0
                    eff  = data[pos+3] if b & 0x08 else 0
                    prm  = data[pos+4] if b & 0x10 else 0
                    pos += bin(b & 0x1F).count("1")
                else:
                    note, ins, vol, eff, prm = data[pos-1:pos+4]
                    pos += 4

                if note or ins or eff:
                    events.append({
                        "pattern_order": order_idx,
                        "pattern": pat_idx,
                        "row": row,
                        "channel": ch,
                        "note": note_name(note),
                        "instrument": ins or None,
                        "volume": vol or None,
                        "effect": eff or None,
                        "param": prm or None
                    })

    out = {
        "name": song_name,
        "path": str(p.resolve()),
        "format": "xm",
        "events": events,
        "events_count": len(events)
    }

    with open(p.with_suffix(".xm.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2, ensure_ascii=False)

    return out
