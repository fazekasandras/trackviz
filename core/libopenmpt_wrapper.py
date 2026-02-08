# core/libopenmpt_wrapper.py
import ctypes
from ctypes import c_void_p, c_int32, c_float, c_char_p, c_size_t, c_double


# --- DLL betöltés ---
LIB = ctypes.cdll.LoadLibrary("libs/libopenmpt.dll")


# --- Típusok ---
LIB.openmpt_module_create_from_memory.restype = c_void_p
LIB.openmpt_module_create_from_memory.argtypes = [
    ctypes.c_char_p, c_size_t, c_void_p, c_void_p, c_void_p
]

LIB.openmpt_module_destroy.argtypes = [c_void_p]

LIB.openmpt_module_get_num_patterns.restype = c_int32
LIB.openmpt_module_get_num_patterns.argtypes = [c_void_p]

LIB.openmpt_module_get_num_channels.restype = c_int32
LIB.openmpt_module_get_num_channels.argtypes = [c_void_p]

LIB.openmpt_module_get_pattern_num_rows.restype = c_int32
LIB.openmpt_module_get_pattern_num_rows.argtypes = [c_void_p, c_int32]

LIB.openmpt_module_get_pattern_row_channel_command.restype = c_int32
LIB.openmpt_module_get_pattern_row_channel_command.argtypes = [
    c_void_p, c_int32, c_int32, c_int32, c_int32
]

LIB.openmpt_module_get_num_orders.restype = c_int32
LIB.openmpt_module_get_num_orders.argtypes = [c_void_p]

LIB.openmpt_module_get_order_pattern.restype = c_int32
LIB.openmpt_module_get_order_pattern.argtypes = [c_void_p, c_int32]

# --- Time, Duration ---
LIB.openmpt_module_get_current_tempo.restype = c_float
LIB.openmpt_module_get_current_tempo.argtypes = [c_void_p]

LIB.openmpt_module_get_current_speed.restype = c_int32
LIB.openmpt_module_get_current_speed.argtypes = [c_void_p]

LIB.openmpt_module_set_position_seconds.restype = c_float
LIB.openmpt_module_set_position_seconds.argtypes = [
    c_void_p,
    c_double,
]

LIB.openmpt_module_get_duration_seconds.restype = c_float
LIB.openmpt_module_get_duration_seconds.argtypes = [c_void_p]

# --- Pattern names ---
LIB.openmpt_module_get_pattern_name.restype = c_char_p
LIB.openmpt_module_get_pattern_name.argtypes = [c_void_p, c_int32]

# --- Channel names ---
LIB.openmpt_module_get_channel_name.restype = c_char_p
LIB.openmpt_module_get_channel_name.argtypes = [c_void_p, c_int32]

# --- Sample API ---
LIB.openmpt_module_get_num_samples.restype = c_int32
LIB.openmpt_module_get_num_samples.argtypes = [c_void_p]

LIB.openmpt_module_get_sample_name.restype = ctypes.c_char_p
LIB.openmpt_module_get_sample_name.argtypes = [c_void_p, c_int32]

# --- Instrument API (ha van) ---
LIB.openmpt_module_get_num_instruments.restype = c_int32
LIB.openmpt_module_get_num_instruments.argtypes = [c_void_p]

LIB.openmpt_module_get_instrument_name.restype = ctypes.c_char_p
LIB.openmpt_module_get_instrument_name.argtypes = [c_void_p, c_int32]


class PatternCell:
    def __init__(self, note, instrument, volume, command, param):
        self.note = note
        self.instrument = instrument
        self.volume = volume
        self.command = command
        self.param = param

    def is_tempo_change(self) -> bool:
        return self.command in (0x0F, 0x14)

    def tempo_value(self):
        return self.param

class Module:
    def __init__(self, data: bytes):
        buf = ctypes.create_string_buffer(data)
        self._mod = LIB.openmpt_module_create_from_memory(
            buf, len(data), None, None, None
        )

    # -------- Pattern meta ----------
    def get_num_patterns(self):
        return LIB.openmpt_module_get_num_patterns(self._mod)

    def get_num_channels(self):
        return LIB.openmpt_module_get_num_channels(self._mod)

    def get_pattern_num_rows(self, pat):
        return LIB.openmpt_module_get_pattern_num_rows(self._mod, pat)

    def get_pattern_row_channel(self, pat, row, ch):
        note = LIB.openmpt_module_get_pattern_row_channel_command(self._mod, pat, row, ch, 0)
        inst = LIB.openmpt_module_get_pattern_row_channel_command(self._mod, pat, row, ch, 1)
        vol  = LIB.openmpt_module_get_pattern_row_channel_command(self._mod, pat, row, ch, 2)
        cmd  = LIB.openmpt_module_get_pattern_row_channel_command(self._mod, pat, row, ch, 3)
        prm  = LIB.openmpt_module_get_pattern_row_channel_command(self._mod, pat, row, ch, 4)
        return PatternCell(note, inst, vol, cmd, prm)
    
    # -------- Pattern names --------
    def get_pattern_names(self) -> dict[int, str]:
        names = {}
        for p in range(self.get_num_patterns()):
            raw = LIB.openmpt_module_get_pattern_name(self._mod, p)
            if raw:
                names[p] = raw.decode("utf8")
        return names
        
    # -------- Order / Sequence --------
    def get_num_orders(self) -> int:
        return LIB.openmpt_module_get_num_orders(self._mod)

    def get_order_list(self) -> list[int]:
        num = self.get_num_orders()
        return [
            LIB.openmpt_module_get_order_pattern(self._mod, i)
            for i in range(num)
        ]
        
    # -------- Channel names --------
    def get_channel_names(self) -> dict[int, str]:
        names = {}
        for ch in range(self.get_num_channels()):
            raw = LIB.openmpt_module_get_channel_name(self._mod, ch)
            if raw:
                names[ch] = raw.decode("utf8")
        return names

    # -------- Samples ----------
    def get_num_samples(self):
        return LIB.openmpt_module_get_num_samples(self._mod)

    def get_sample_name(self, idx):
        raw = LIB.openmpt_module_get_sample_name(self._mod, idx)
        return raw.decode("utf8") if raw else ""

    # -------- Instruments --------
    def get_num_instruments(self):
        return LIB.openmpt_module_get_num_instruments(self._mod)

    def get_instrument_name(self, idx):
        raw = LIB.openmpt_module_get_instrument_name(self._mod, idx)
        return raw.decode("utf8") if raw else ""

    def __del__(self):
        if hasattr(self, "_mod") and self._mod:
            LIB.openmpt_module_destroy(self._mod)
            
    # -------- Duration --------
    def get_duration_seconds(self) -> float:
        return float(LIB.openmpt_module_get_duration_seconds(self._mod))
"""       
    # -------- Tempo / Speed --------
    def get_start_bpm_and_speed(self):
        self.set_position_seconds(0.0)
        bpm = LIB.openmpt_module_get_current_tempo(self._mod)
        speed = LIB.openmpt_module_get_current_speed(self._mod)
        return bpm, speed
    # -------- Playback position --------
    def set_position_seconds(self, seconds: float) -> float:
        return float(LIB.openmpt_module_set_position_seconds(self._mod, seconds))
"""