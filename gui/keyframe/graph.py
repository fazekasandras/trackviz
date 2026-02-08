# gui/keyframe/graph.py

class KeyframeGraph:
    def __init__(self, canvas):
        self.canvas = canvas

    # ---------- coordinate transforms ----------

    def time_to_x(self, time_ms, duration_ms):
        w = max(1, self.canvas.winfo_width())
        return (time_ms / max(1, duration_ms)) * w

    def value_to_y(self, value):
        h = max(1, self.canvas.winfo_height())
        return h - (value * h)

    # ---------- render ----------

    def redraw(self, *, points, duration_ms):
        c = self.canvas
        c.delete("all")

        if not points:
            return

        pts = [
            (
                self.time_to_x(p.time_ms, duration_ms),
                self.value_to_y(p.value)
            )
            for p in points
        ]

        for i in range(len(pts) - 1):
            c.create_line(*pts[i], *pts[i + 1], fill="#4aa3ff", width=2)

        for x, y in pts:
            r = 4
            c.create_oval(
                x - r, y - r,
                x + r, y + r,
                fill="#ffffff",
                outline="#000000"
            )
