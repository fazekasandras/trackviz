# core/envelope_template_mapper.py

class EnvelopeTemplateMapper:
    @staticmethod
    def points_to_template(
        envelope: dict,
        time_engine,
        envelope_type: str
    ) -> list[dict]:
        """
        envelope:
            {
              "points": [(tick, value), ...],
              "enabled": bool
            }

        envelope_type: "volume" | "pan" | "pitch"
        """

        if not envelope.get("enabled"):
            return []

        points = envelope.get("points", [])
        if not points:
            return []

        tpl = []

        for tick, raw_val in points:
            # ⏱️ tick → ms
            ms = int(time_engine.tick_to_seconds(tick) * 1000)

            # 🎚️ value normalization
            if envelope_type == "volume":
                # IT volume envelope: 0..64
                value = raw_val / 64.0

            elif envelope_type == "pan":
                # IT pan envelope: -32 .. +32
                value = raw_val / 32.0   # → -1 .. +1

            elif envelope_type == "pitch":
                # IT pitch envelope: -32 .. +32
                value = raw_val / 32.0   # → -1 .. +1

            else:
                raise ValueError(f"Unknown envelope type: {envelope_type}")

            tpl.append({
                "ms": ms,
                "value": round(value, 6),
                "interp": "linear"
            })

        # biztonság kedvéért idő szerint
        tpl.sort(key=lambda p: p["ms"])
        return tpl
