# core/render/bind_service.py
class BindService:
    def bind_segment_to_event(
        self,
        *,
        event: dict,
        segment_points: list[dict],
        mode: str = "stretch",
    ) -> list[tuple[float, float]]:
        """
        Returns absolute timeline points: [(time_ms, value), ...]
        """

        if not segment_points:
            return []

        event_start_ms = event["time_seconds"] * 1000.0
        event_duration_ms = self._get_event_duration(event)

        segment_duration_ms = max(p["time_ms"] for p in segment_points)
        if segment_duration_ms <= 0:
            return []

        result = []

        for p in segment_points:
            if mode == "stretch":
                scale = event_duration_ms / segment_duration_ms
                t = event_start_ms + p["time_ms"] * scale

            elif mode == "clamp":
                if p["time_ms"] > event_duration_ms:
                    continue
                t = event_start_ms + p["time_ms"]

            elif mode == "loop":
                t = event_start_ms + (p["time_ms"] % event_duration_ms)

            else:
                raise ValueError(f"Unknown bind mode: {mode}")

            result.append((t, p["value"]))

        return result

    def _get_event_duration(self, event: dict) -> float:
        # IDEIGLENES: pontosan úgy viselkedik, mint régen
        return event.get("duration_ms", 100.0)
