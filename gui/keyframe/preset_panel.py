# gui/keyframe/preset_panel.py
import customtkinter as ctk
from tkinter import simpledialog


class KeyframePresetPanel(ctk.CTkFrame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.ctrl = controller

        self.listbox = ctk.CTkListbox(self)
        self.listbox.pack(fill="both", expand=True)

        ctk.CTkButton(self, text="Load", command=self.load).pack(fill="x")
        ctk.CTkButton(self, text="Save", command=self.save).pack(fill="x")

        self.refresh()

    def refresh(self):
        self.listbox.delete(0, "end")
        for name in self.ctrl.list_presets():
            self.listbox.insert("end", name)

    def load(self):
        sel = self.listbox.curselection()
        if not sel:
            return
        name = self.listbox.get(sel[0])
        self.ctrl.load_preset(name)

    def save(self):
        name = simpledialog.askstring("Preset name", "Name:")
        if not name:
            return
        self.ctrl.save_preset(name)
        self.refresh()
