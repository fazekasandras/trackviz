# core/debug.py

def debug_envelopes(track):
    for inst in track.instruments:
        for k in ("vol_envelope", "pan_envelope", "pitch_envelope"):
            env = getattr(inst, k)
            if env:
                print(
                    inst.idx, k,
                    "enabled=", env.enabled,
                    "points=", len(env.points)
                )