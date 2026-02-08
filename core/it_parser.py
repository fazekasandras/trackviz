# core/it_parser.py
from typing import Dict
import struct

_NOTE_NAMES = ["C-", "C#", "D-", "D#", "E-", "F-", "F#", "G-", "G#", "A-", "A#", "B-"]

def note_to_str(note: int | None):
    if note in (None, 0, 255):
        return None
    n = note - 1
    return f"{_NOTE_NAMES[n % 12]}{n // 12}"


class ITParser:
    """
    IT-specifikus zenei logika + instrument/envelope parser
    SQL-alapú workflow-hoz.
    """

    def __init__(self, raw_data: bytes):
        if raw_data[:4] != b"IMPM":
            raise ValueError("Not an IT file")

        self.data = raw_data
        self._instrument_id = 0
        self._envelope_point_id = 0
        self._last_instrument_by_channel: Dict[int, int] = {}

    # ================= PUBLIC API =================
    def build_instruments(self, track: dict):
        """
        Instrument + envelope adatok beolvasása az IT fájlból.
        'track' dict, legalább 'track_id' kulccsal.
        """
        data = self.data
        ins_num = struct.unpack_from("<H", data, 0x22)[0]
        ord_num = struct.unpack_from("<H", data, 0x20)[0]

        base = 0xC0
        ins_tab = base + ord_num
        instrument_offsets = [
            struct.unpack_from("<I", data, ins_tab + i * 4)[0]
            for i in range(ins_num)
        ]

        instruments = track.setdefault("instruments", {})

        for idx, ofs in enumerate(instrument_offsets, start=1):
            if ofs == 0 or data[ofs:ofs+4] != b"IMPI":
                continue

            name = data[ofs+4:ofs+30].split(b"\0")[0].decode("latin1")
            ins = {
                "instrument_id": self._next_instrument_id(),
                "track_id": track["track_id"],
                "name": name,
                "raw_index": idx,
                "assigned_samples": [],
                "note_map": {},
                "envelope_volume_enabled": False,
                "envelope_panning_enabled": False,
                "envelope_pitch_enabled": False,
                "envelope_loop_start": None,
                "envelope_loop_end": None,
                "envelope_sustain_point": None,
                "envelope_volume_points": [],
                "envelope_panning_points": [],
                "envelope_pitch_points": [],
            }

            env_ofs = ofs + 0x100 + 240  # IMPI_SIZE + KEYMAP_SIZE
            env_ofs += self._read_envelope(data, env_ofs, ins, "volume")
            env_ofs += self._read_envelope(data, env_ofs, ins, "panning")
            self._read_envelope(data, env_ofs, ins, "pitch")

            instruments[ins["instrument_id"]] = ins

    def apply_music_logic(self, ev: dict):
        """
        Egy pattern row dict gazdagítása IT-specifikus zenei logikával.
        """
        if ev.get("instrument_raw"):
            self._last_instrument_by_channel[ev["channel"]] = ev["instrument_raw"]
        else:
            ev["imp_instrument_raw"] = self._last_instrument_by_channel.get(ev["channel"])

        ev["note_human"] = note_to_str(ev.get("note_raw"))
        ev["instrument_human"] = ev.get("instrument_raw")
        ev["imp_instrument_human"] = ev.get("imp_instrument_raw")
        ev["volume_human"] = ev.get("volume_raw")

        fx = ev.get("effect_raw")
        prm = ev.get("effect_param_raw")
        if fx is None:
            return

        # --- TIME ENGINE EFFECTS ---
        ev.setdefault("time_engine", {})

        if fx == 0x0F:  # Fxx – set speed / tempo
            ev["time_engine"]["set_speed_or_tempo"] = prm
        elif fx == 0x14:  # Txx – tempo slide
            hi, lo = prm >> 4, prm & 0x0F
            if hi == 0 and lo > 0:
                ev["time_engine"]["tempo_slide"] = -lo
            elif lo == 0 and hi > 0:
                ev["time_engine"]["tempo_slide"] = +hi
        elif fx == 0x0A:  # Axx – global volume slide
            hi, lo = prm >> 4, prm & 0x0F
            if hi == 0 and lo > 0:
                ev["time_engine"]["global_volume_slide"] = -lo
            elif lo == 0 and hi > 0:
                ev["time_engine"]["global_volume_slide"] = +hi
        elif fx == 0x16:  # Vxx – set global volume
            ev["time_engine"]["global_volume_set"] = prm
        elif fx == 0x02:  # Bxx – pattern jump
            ev["time_engine"]["pattern_jump"] = prm
        elif fx == 0x03:  # Cxx – pattern break
            ev["time_engine"]["pattern_break"] = prm
        elif fx == 0x0E:  # Exx – extended
            sub = prm >> 4
            val = prm & 0x0F
            if sub == 0x06:
                if val == 0:
                    ev["time_engine"]["pattern_loop_start"] = True
                else:
                    ev["time_engine"]["pattern_loop"] = val

    # ================= ENVELOPE PARSING =================
    def _read_envelope(self, data, offset, instrument: dict, env_type: str):
        flags = data[offset]
        nodes = data[offset + 1]
        loop_start = data[offset + 2]
        loop_end = data[offset + 3]
        sustain = data[offset + 4]

        enabled = bool(flags & 1)
        instrument[f"envelope_{env_type}_enabled"] = enabled
        target = instrument.setdefault(f"envelope_{env_type}_points", [])

        pos = offset + 6
        for _ in range(nodes):
            value = data[pos]
            if env_type == "pitch" and value >= 128:
                value -= 256

            tick = data[pos + 1] | (data[pos + 2] << 8)
            target.append({
                "envelope_point_id": self._next_envelope_point_id(),
                "instrument_id": instrument["instrument_id"],
                "tick": tick,
                "value": value,
                "time_seconds": 0.0
            })
            pos += 3

        instrument["envelope_loop_start"] = loop_start
        instrument["envelope_loop_end"] = loop_end
        instrument["envelope_sustain_point"] = sustain

        return 6 + nodes * 3

    # ================= ID HELPERS =================
    def _next_instrument_id(self):
        self._instrument_id += 1
        return self._instrument_id

    def _next_envelope_point_id(self):
        self._envelope_point_id += 1
        return self._envelope_point_id
