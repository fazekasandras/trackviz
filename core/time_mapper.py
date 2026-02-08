# core/time_mapper.py

class TimeMapper:
    """
    GUI helper: seconds <-> pixels
    DOES NOT know about BPM / ticks / rows
    """

    def __init__(self, view_width_px, zoom=1.0, offset_sec=0.0):
        self.view_width_px = view_width_px
        self.zoom = zoom
        self.offset_sec = offset_sec

    # --- time ↔ pixel ---

    def time_to_pixel(self, time_sec, total_time_sec):
        if total_time_sec <= 0:
            return 0

        visible_time = total_time_sec / self.zoom
        t = time_sec - self.offset_sec
        return (t / visible_time) * self.view_width_px

    def pixel_to_time(self, x_px, total_time_sec):
        visible_time = total_time_sec / self.zoom
        return (x_px / self.view_width_px) * visible_time + self.offset_sec