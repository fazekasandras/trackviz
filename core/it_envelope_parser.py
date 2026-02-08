from trackviz.core.it_envelope import ITEnvelope, EnvelopeType


FLAG_ENABLED  = 0b00000010
FLAG_LOOP     = 0b00000100
FLAG_SUSTAIN  = 0b00001000
FLAG_CARRY    = 0b00010000


def parse_it_envelope(
    lines: list[str],
    env_type: EnvelopeType
) -> ITEnvelope:
    """
    Parses an OpenMPT / IT envelope export (volume / pan / pitch).
    """

    if not lines or not lines[0].startswith("ModPlug Tracker Envelope"):
        raise ValueError("Not a ModPlug Tracker Envelope")

    # --- flags line ---
    flags = list(map(int, lines[1].split(",")))
    flag_byte = flags[0]

    enabled = bool(flag_byte & FLAG_ENABLED)
    loop = bool(flag_byte & FLAG_LOOP)
    sustain = bool(flag_byte & FLAG_SUSTAIN)
    carry = bool(flag_byte & FLAG_CARRY)

    points: list[tuple[int, int]] = []

    for line in lines[2:]:
        line = line.strip()

        if line == "255":
            break

        tick_str, val_str = line.split(",")
        points.append((int(tick_str), int(val_str)))

    return ITEnvelope(
        type=env_type,
        enabled=enabled,
        loop=loop,
        sustain=sustain,
        carry=carry,
        points=points
    )
