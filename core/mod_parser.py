# core\mod_parser.py
import struct, json, os
from pathlib import Path
from collections import OrderedDict

# Period->note table (ProTracker common)
PERIOD_TO_NOTE = {
    1712: "C-3", 1616: "C#3", 1524: "D-3", 1440: "D#3", 1356: "E-3", 1280: "F-3",
    1208: "F#3", 1140: "G-3", 1076: "G#3", 1016: "A-3", 960: "A#3", 907: "B-3",
    856: "C-4", 808: "C#4", 762: "D-4", 720: "D#4", 678: "E-4", 640: "F-4",
    604: "F#4", 570: "G-4", 538: "G#4", 508: "A-4", 480: "A#4", 453: "B-4",
    428: "C-5", 404: "C#5", 381: "D-5", 360: "D#5", 339: "E-5", 320: "F-5",
    302: "F#5", 285: "G-5", 269: "G#5", 254: "A-5", 240: "A#5", 226: "B-5"
}

def parse_mod(path: Path):
    """Read a classic ProTracker .mod and return basic structure and raw patterns.
    Returns dict with title, samples, pattern_table, patterns (raw bytes), channels, num_patterns.
    """
    data = path.read_bytes()
    title = data[0:20].rstrip(b'\x00').decode('ascii', errors='replace')
    samples = []
    offset = 20
    for i in range(31):
        name = data[offset:offset+22].rstrip(b'\x00').decode('ascii', errors='replace')
        length_words = struct.unpack('>H', data[offset+22:offset+24])[0]
        length = length_words * 2
        finetune = data[offset+24]
        volume = data[offset+25]
        loop_start = struct.unpack('>H', data[offset+26:offset+28])[0] * 2
        loop_len = struct.unpack('>H', data[offset+28:offset+30])[0] * 2
        samples.append({'name': name, 'length': length, 'finetune': finetune, 'volume': volume,
                        'loop_start': loop_start, 'loop_len': loop_len})
        offset += 30

    song_length = data[offset]
    restart = data[offset+1]
    pattern_table = list(data[offset+2:offset+130])
    offset += 130
    signature = data[offset:offset+4].decode('ascii', errors='replace')
    offset += 4

    channels = 4
    if signature.endswith('CHN') and signature[0].isdigit():
        try:
            channels = int(signature[0])
        except:
            channels = 4
    elif signature in ('8CHN', 'OCTA'):
        channels = 8

    num_patterns = max(pattern_table[:song_length]) + 1 if pattern_table[:song_length] else 0
    pattern_data_offset = offset
    pattern_size = 64 * channels * 4
    patterns = []
    for p in range(num_patterns):
        p_offset = pattern_data_offset + p * pattern_size
        patterns.append(data[p_offset:p_offset+pattern_size])

    return {
        'title': title,
        'samples': samples,
        'song_length': song_length,
        'pattern_table': pattern_table[:song_length],
        'signature': signature,
        'channels': channels,
        'num_patterns': num_patterns,
        'patterns': patterns
    }

def parse_pattern(pattern_bytes: bytes, channels: int):
    rows = []
    idx = 0
    for _ in range(64):
        row = []
        for _ in range(channels):
            b0, b1, b2, b3 = pattern_bytes[idx:idx+4]
            idx += 4
            sample = ((b0 & 0xF0) >> 4) | (b2 & 0xF0)
            period = ((b0 & 0x0F) << 8) | b1
            effect = b2 & 0x0F
            param = b3
            note = PERIOD_TO_NOTE.get(period)
            row.append({'sample': sample, 'period': period, 'note': note, 'effect': effect, 'param': param})
        rows.append(row)
    return rows

def extract_events(mod):
    events = []
    for p_order, pat_idx in enumerate(mod['pattern_table']):
        if pat_idx >= len(mod['patterns']):
            continue
        rows = parse_pattern(mod['patterns'][pat_idx], mod['channels'])
        for r_idx, row in enumerate(rows):
            for ch_idx, cell in enumerate(row):
                # we'll include events that have note/sample/effect info
                if cell.get('note') or cell.get('sample') or cell.get('effect'):
                    events.append({
                        'pattern_order': p_order,
                        'pattern': pat_idx,
                        'row': r_idx,
                        'channel': ch_idx,
                        'note': cell.get('note'),
                        'period': cell.get('period'),
                        'sample': cell.get('sample'),
                        'effect': cell.get('effect'),
                        'param': cell.get('param')
                    })
    return events

def add_timing(events):
    # simple ProTracker timing: default speed=6, bpm=125. F-effect updates speed/BPM
    speed, bpm = 6, 125
    tick_time = 2.5 / bpm
    row_time = tick_time * speed
    time_cursor = 0.0
    row_times = {}
    pairs = sorted({(e['pattern_order'], e['row']) for e in events})
    for p_order, r in pairs:
        row_times[(p_order, r)] = time_cursor
        row_events = [e for e in events if e['pattern_order']==p_order and e['row']==r]
        for e in row_events:
            if e.get('effect') == 15:
                param = e.get('param', 0)
                if param <= 31:
                    speed = param
                else:
                    bpm = param
                tick_time = 2.5 / bpm
                row_time = tick_time * speed
        time_cursor += row_time
    for e in events:
        e['time_seconds'] = row_times.get((e['pattern_order'], e['row']), 0.0)
    return events, time_cursor