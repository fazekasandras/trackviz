# gui/controllers/template_controller.py

class TemplateController:
    def set_template(self, points: list[dict]) -> None

    def get_template(self) -> list[dict]

    def bpm_snap(self, bpm: int) -> None
    def clamp(self, vmin: float, vmax: float) -> None
    def normalize(self) -> None
    def invert(self) -> None
    def mirror_time(self) -> None
    def time_warp(self, power: float) -> None
    def on_preview():
        tpl = template_controller.get_template()
        preview_engine.render(tpl)

