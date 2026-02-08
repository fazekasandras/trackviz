# gui/trackviz_gui.py
import customtkinter as ctk
import tkinter as tk

from pathlib import Path
from tkinter import messagebox, filedialog
from trackviz.core.automation.compiler import AutomationCurveCompiler
from trackviz.core.track_export import export_track_to_json

from trackviz.gui.keyframe.graph import KeyframeGraph
from trackviz.gui.keyframe.editor_controller import KeyframeEditorController
from trackviz.core.keyframe.preset_registry import KeyframePresetRegistry

from trackviz.gui.controller import Controller
from trackviz.database.database import UIState, TrackTable
from trackviz.core.query.context import QueryContext
from trackviz.core.query.services.channel import ChannelQuery

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class TrackVizGUI(ctk.CTk):
    def __init__(self, database, track_importer, track_query):
        super().__init__()
        self.title("TrackViz")
        self.geometry("1300x820")

        # --- UI STATE ---
        self.db = database

        self.controller = Controller(
            database=self.db,
            track_importer=track_importer,
            track_query=track_query,
            gui=self
        )

        # --- CORE ---
        preset_registry = KeyframePresetRegistry(Path("keyframe_presets.json"))
        preset_registry.load()

        # --- UI ---
        self._build_ui()

        # --- GRAPH ---
        self.kf_graph = KeyframeGraph(self.kf_canvas)
        
        # --- KEYFRAME EDITOR CONTROLLER ---
        self.kf_editor_controller = KeyframeEditorController(gui=self, controller=self.controller)

        # --- EVENTS ---
        self.kf_canvas.bind("<Button-1>", self.kf_editor_controller.on_mouse_down)
        self.kf_canvas.bind("<B1-Motion>", self.kf_editor_controller.on_mouse_drag)
        self.kf_canvas.bind("<ButtonRelease-1>", self.kf_editor_controller.on_mouse_up)
        self.bind("<Delete>", lambda e: self.kf_editor_controller.delete_selected())


    # ---------------- UI ----------------
    def _build_ui(self):
        root_tabs = ctk.CTkTabview(self)
        root_tabs.pack(fill="both", expand=True, padx=8, pady=8)

        tab_main = root_tabs.add("Main")
        tab_script = root_tabs.add("Script")

        main = ctk.CTkFrame(tab_main)
        main.pack(fill="both", expand=True)

        script_frame = ctk.CTkFrame(tab_script)
        script_frame.pack(fill="both", expand=True)

        ctk.CTkLabel(script_frame, text="Script / Expressions").pack(anchor="w")

        # ===== LEFT COLUMN =====
        track_col = ctk.CTkFrame(main, width=320)
        track_col.pack(side="left", fill="y", padx=6, pady=4)
        track_col.pack_propagate(False)

        track_left = ctk.CTkFrame(track_col)
        track_left.pack(side="left", fill="both", expand=True)

        track_right = ctk.CTkFrame(track_col)
        track_right.pack(side="left", fill="both", expand=True)

        # ===== MIDDLE =====
        middle = ctk.CTkFrame(main, width=320)
        middle.pack(side="left", fill="y", padx=6, pady=6)
        middle.pack_propagate(False)

        # ----- MIDDLE: SVG target assignment -----
        ctk.CTkLabel(middle, text="🎯 Object Assignment (SVG)").pack(anchor="w")
        ctk.CTkButton(middle, text="Open SVG").pack(fill="x", pady=4)

        ctk.CTkLabel(middle, text="SVG Objects (by id)").pack(anchor="w", pady=(6,0))
        self.svg_object_list = tk.Listbox(middle, height=8, exportselection=False)
        self.svg_object_list.pack(fill="x", pady=4)
        self.svg_object_list.bind("<<ListboxSelect>>")

        ctk.CTkLabel(middle, text="Object Attributes").pack(anchor="w", pady=(6,0))
        self.svg_attr_list = tk.Listbox(middle, height=6, exportselection=False)
        self.svg_attr_list.pack(fill="x", pady=4)
        self.svg_attr_list.bind("<<ListboxSelect>>")

        self.svg_status = ctk.CTkLabel(middle, text="No SVG loaded")
        self.svg_status.pack(anchor="w", pady=(6,0))

        right = ctk.CTkFrame(main)
        right.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        # ----- LEFT: Track / Filter -----
        ctk.CTkLabel(track_left, text="Tracks / Filter").pack(anchor="w")

        # Track list
        self.track_list = tk.Listbox(track_left, height=5, exportselection=False)
        self.track_list.pack(fill="x", pady=4)
        self.track_list.bind("<<ListboxSelect>>", self.on_track_select)

        ctk.CTkButton(
            track_left,
            text="Add Track",
            command=self.on_add_track
        ).pack(fill="x", pady=(0, 6))

        ctk.CTkLabel(track_left, text="Channels").pack(anchor="w")
        self.channel_list = tk.Listbox(track_left, height=5, selectmode="multiple", exportselection=False)
        self.channel_list.pack(fill="x", pady=4)
        self.channel_list.bind("<<ListboxSelect>>",self.on_channel_select)

        ctk.CTkLabel(track_left, text="Row Type").pack(anchor="w")
        self.rowtype_list = tk.Listbox(track_left, height=4, exportselection=False)
        for r in ["Note", "Instrument", "Volume", "Effect"]:
            self.rowtype_list.insert("end", r)
        self.rowtype_list.pack(fill="x", pady=4)
        self.rowtype_list.bind("<<ListboxSelect>>",self.on_rowtype_select)

        self.show_implicit_instruments = tk.BooleanVar(value=False)       
        ctk.CTkCheckBox(track_left, text="Show implicit instruments", variable=self.show_implicit_instruments).pack(anchor="w", pady=4)

        # ----- ELEMENTS -----
        ctk.CTkLabel(track_right, text="Elements").pack(anchor="w")
        self.element_list = tk.Listbox(track_right, height=4, selectmode="browse", exportselection=False)
        self.element_list.pack(fill="both", pady=4, expand=True)
        self._element_objects: list = []
        self.element_list.bind("<<ListboxSelect>>",self.on_element_select)
        

        # ----- INSTRUMENT TABS -----
        self.instrument_tabs = ctk.CTkTabview(track_right, height=260)
        self.instrument_tabs.pack(fill="x", pady=(6, 4))

        self.instrument_tabs.add("Notes")
        self.instrument_tabs.add("Volumes")

        self.instrument_notes_list = tk.Listbox(self.instrument_tabs.tab("Notes"), selectmode="multiple", exportselection=False, height=5)
        self.instrument_notes_list.pack(fill="both", expand=True, padx=4, pady=4)

        self.instrument_volumes_list = tk.Listbox(
            self.instrument_tabs.tab("Volumes"),
            selectmode="multiple",
            exportselection=False,
            height=5
        )
        self.instrument_volumes_list.pack(fill="both", expand=True, padx=4, pady=4)
        ctk.CTkButton(track_right, text="Export Track JSON", command=self.export_track_json).pack(side="left")

        
        # ----- RIGHT: Segment manipulátor (bal) + Segment View (jobb) -----
        ctk.CTkLabel(right, text="📈 Animation Keypoints").pack(anchor="w")

        # container: manipulator (bal) + view (jobb)
        right_top = ctk.CTkFrame(right)
        right_top.pack(fill="both", expand=True, pady=(6,8))

        # --- Segment MANIPULÁTOR – FIX MAGASSÁG + SCROLL ---
        manip_container = ctk.CTkFrame(right_top, width=160)
        manip_container.pack(side="left", fill="y", pady=2)
        manip_container.pack_propagate(False)
        manip_container.configure(height=420)

        # ✅ külön keret a canvas + scrollbar számára
        scroll_wrap = ctk.CTkFrame(manip_container)
        scroll_wrap.pack(fill="both", expand=True)

        manip_canvas = tk.Canvas(
            scroll_wrap,
            bg="#000000",
            highlightthickness=0,
            width=150
        )
        manip_canvas.pack(side="left", fill="both", expand=True)

        manip_scroll = tk.Scrollbar(
            scroll_wrap,
            orient="vertical",
            command=manip_canvas.yview,
        )
        manip_scroll.pack(side="right", fill="y")

        manip_canvas.configure(yscrollcommand=manip_scroll.set)

        manip_frame = ctk.CTkFrame(manip_canvas)
        manip_window = manip_canvas.create_window(
            (0, 0),
            window=manip_frame,
            anchor="nw"
        )

        # 🔁 SCROLLREGION FRISSÍTÉS – KRITIKUS
        def _on_frame_configure(event):
            manip_canvas.configure(
                scrollregion=manip_canvas.bbox("all")
            )

        manip_frame.bind("<Configure>", _on_frame_configure)

        # 🎯 SZÉLESSÉG SZINKRON
        def _on_canvas_configure(event):
            manip_canvas.itemconfigure(
                manip_window,
                width=event.width
            )

        manip_canvas.bind("<Configure>", _on_canvas_configure)

        # 🖱️ EGÉRGÖRGŐ – EGYSZERŰ, STABIL
        def _on_mousewheel(event):
            if event.delta:
                manip_canvas.yview_scroll(int(-event.delta / 120), "units")
            elif event.num == 4:
                manip_canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                manip_canvas.yview_scroll(1, "units")

        manip_canvas.bind("<Enter>", lambda e: manip_canvas.bind_all("<MouseWheel>", _on_mousewheel))
        manip_canvas.bind("<Leave>", lambda e: manip_canvas.unbind_all("<MouseWheel>"))
        manip_canvas.bind("<Button-4>", _on_mousewheel)
        manip_canvas.bind("<Button-5>", _on_mousewheel)

        # ✅ BELSŐ TARTALOM

        ctk.CTkLabel(manip_frame, text="Segment Manipulátor").pack(anchor="w", pady=(6,4), padx=6)

        # Pontműveletek lenyíló (Felülírja / Hozzáadja)
        ctk.CTkLabel(manip_frame, text="Pontműveletek").pack(anchor="w", padx=6, pady=(6,2))
        self.point_op_menu = ctk.CTkOptionMenu(
            manip_frame,
            values=["Felülírja", "Hozzáadja"],
        )
        self.point_op_menu.pack(fill="x", padx=6, pady=(0,6))
        
        # ✅ Kezdés mód
        ctk.CTkLabel(manip_frame, text="Kezdés").pack(anchor="w", padx=6, pady=(6,2))
        self.start_mode_menu = ctk.CTkOptionMenu(
            manip_frame,
            values=["Elejétől", "Folytatólagos"],
        )
        self.start_mode_menu.pack(fill="x", padx=6, pady=(0,8))
       
        ctk.CTkLabel(manip_frame, text="Segment Műveletek").pack(anchor="w", padx=6, pady=(10,4))
        
        # BPM SNAP (120 / 140 / 174 / Custom)
        ctk.CTkLabel(manip_frame, text="BPM Snap").pack(anchor="w", padx=6, pady=(10,2))

        self.bpm_var = tk.IntVar(value=120)
        ctk.CTkOptionMenu(
            manip_frame,
            values=["120", "140", "174", "Custom"],
            variable=self.bpm_var,
        ).pack(fill="x", padx=6, pady=(0,4))

        ctk.CTkButton(manip_frame, text="🔁 Invert (Value)", command=self.on_segment_invert).pack(fill="x", padx=6, pady=2)
        ctk.CTkButton(manip_frame, text="🪞 Mirror (Time)").pack(fill="x", padx=6, pady=2)
        ctk.CTkButton(manip_frame, text="📏 Normalize").pack(fill="x", padx=6, pady=(2,8))
        
        ctk.CTkLabel(manip_frame, text="Value Clamp").pack(anchor="w", padx=6, pady=(10,2))

        # VALUE CLAMP (min / max limit)
        self.clamp_min = tk.DoubleVar(value=0.0)
        self.clamp_max = tk.DoubleVar(value=1.0)

        row = ctk.CTkFrame(manip_frame)
        row.pack(fill="x", padx=6)

        ctk.CTkEntry(row, textvariable=self.clamp_min, width=60).pack(side="left")
        ctk.CTkEntry(row, textvariable=self.clamp_max, width=60).pack(side="right")

        ctk.CTkButton(
            manip_frame,
            text="✂ Clamp"
        ).pack(fill="x", padx=6, pady=(4,8))
        
        # TIME WARP CURVE (MÁSODLAGOS SPLINE)
        ctk.CTkButton(
            manip_frame,
            text="🌀 Time Warp",
            command=lambda: self.kf_time_warp(1.8)
        ).pack(fill="x", padx=6, pady=4)

        # --- Segment View (jobb oszlop) ---
        view_frame = ctk.CTkFrame(right_top)
        view_frame.pack(side="left", fill="both", expand=True)

        self.tpl_tabs = ctk.CTkTabview(view_frame)
        self.tpl_tabs.pack(fill="both", expand=True)

        self.tpl_tabs.add("Segment List")
        self.tpl_tabs.add("Segment Graph")
        self.tpl_tabs.add("Segment Presets")
  

        # ===== TAB 1: Segment LIST =====
        tab_list = self.tpl_tabs.tab("Segment List")

        list_header = ctk.CTkFrame(tab_list)
        list_header.pack(fill="x")

        ctk.CTkLabel(list_header, text="Template Points").pack(side="left")
        ctk.CTkButton(list_header, text="Add", width=70).pack(side="right", padx=2)
        ctk.CTkButton(list_header, text="Edit", width=70).pack(side="right", padx=2)
        ctk.CTkButton(list_header, text="Remove", width=70).pack(side="right", padx=2)

        self.tpl_listbox = tk.Listbox(tab_list, height=6)
        self.tpl_listbox.pack(fill="x", pady=6)
        self.tpl_listbox.bind("<<ListboxSelect>>")

        # ===== TAB 2: Segment Graph =====
        tab_edit = self.tpl_tabs.tab("Segment Graph")
        graph_header = ctk.CTkFrame(tab_edit)
        graph_header.pack(fill="x")
        
        # small helpers: grid snap select
        ctk.CTkLabel(graph_header, text="Grid snap (ms)").pack(anchor="w", padx=6, pady=(8,2))

        # === GRAPH CANVAS ===
        self.kf_canvas = tk.Canvas(tab_edit, height=50, bg="#161616")
        self.kf_canvas.pack(fill="both", expand=True, padx=6, pady=6)

        self.kf_zoom = 1.0
        self.kf_drag_index = None

        # ===== TAB 3: Segment Presets =====
        tab_presets = self.tpl_tabs.tab("Segment Presets")
        
        preset_header = ctk.CTkFrame(tab_presets)
        preset_header.pack(fill="x", pady=4)

        ctk.CTkLabel(preset_header, text="Presets").pack(side="left")

        ctk.CTkButton(
            preset_header,
            text="🆕 New",
            width=80,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            preset_header,
            text="💾 Save Current",
            width=110,
        ).pack(side="right", padx=4)

        ctk.CTkButton(
            preset_header,
            text="🗑 Delete",
            width=80,
        ).pack(side="right", padx=4)

        self.preset_listbox = tk.Listbox(tab_presets)
        self.preset_listbox.pack(fill="both", expand=True, padx=6, pady=6)

        self.preset_listbox.bind("<<ListboxSelect>>")
        
        # Instrument Envelopes
        ctk.CTkLabel(tab_presets, text="Instrument Envelopes").pack(anchor="w", padx=6)

        self.envelope_listbox = tk.Listbox(tab_presets, height=6)
        self.envelope_listbox.pack(fill="x", padx=6, pady=(2,6))
        self.envelope_listbox.bind("<<ListboxSelect>>", self.on_envelope_select)

        # Preview canvas bottom (full width)
        bottom_panel = ctk.CTkFrame(self)
        bottom_panel.pack(fill="x", side="bottom", padx=8, pady=(0,8))
        
        bottom_left = ctk.CTkFrame(bottom_panel)
        bottom_left.pack(side="left", fill="both", expand=True)
        
        bottom_right = ctk.CTkFrame(bottom_panel)
        bottom_right.pack(side="left", fill="both")

        ctk.CTkLabel(bottom_left, text="👀 Preview").pack(anchor="w")
        self.preview_canvas = tk.Canvas(bottom_left, height=160, bg="#111111")
        self.preview_canvas.pack(fill="both", expand=True, pady=6)
        
        # Preview zoom slider
        zoom_row = ctk.CTkFrame(bottom_left)
        zoom_row.pack(fill="x")

        ctk.CTkLabel(zoom_row, text="👀 Preview").pack(side="left")

        self.preview_zoom = tk.DoubleVar(value=1.0)

        ctk.CTkSlider(
            zoom_row,
            from_=0.2,
            to=3.0,
            variable=self.preview_zoom,
            command=lambda e: self.draw_preview()
        ).pack(side="right", fill="x", expand=True, padx=10)
        
        # Generate / options
        ctk.CTkButton(bottom_right, text="📈 Generate Keyframes").pack(side="left", padx=4, pady=6)
        ctk.CTkButton(bottom_right, text="💾 Export Animated SVG").pack(side="left", padx=4, pady=6)

        # status
        self.status = ctk.CTkLabel(self, text="Ready", height=48)
        self.status.pack(fill="x", side="bottom")       
    # --------- STUBS ---------

    def export_track_json(self):
        track = self.get_current_track()

        if not track:
            messagebox.showwarning(
                "Nincs track",
                "Nincs kiválasztott track."
            )
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON", "*.json")]
        )

        if not path:
            return

        export_track_to_json(track, path)

        messagebox.showinfo(
            "Kész",
            f"Exportálva:\n{path}"
        )

    def redraw_keyframe_graph(self, keyframes):
        self.kf_graph.redraw(keyframes)
        
    # ---------- EVENTS ----------
    def on_add_track(self):
        path = filedialog.askopenfilename(title="Select track file")
        if not path:
            return
        self.controller.add_track(path)
        self.refresh_all()

    def on_track_select(self, event):
        sel = self.track_list.curselection()
        if not sel:
            return
        track_id = self.track_list.get(sel[0])[0]
        self.controller.select_track(track_id)
        self.refresh_all()

    def on_channel_select(self, event):
        channels = {int(self.channel_list.get(i)) - 1 for i in self.channel_list.curselection()}
        self.controller.select_channels(channels)
        self.refresh_element_list()

    def on_rowtype_select(self, event):
        sel = self.rowtype_list.curselection()
        if not sel:
            return
        rowtype = self.rowtype_list.get(sel[0])
        self.controller.select_rowtype(rowtype)
        self.refresh_element_list()

    def on_element_select(self, event):
        sel = self.element_list.curselection()
        if not sel:
            return

        el = self._element_objects[sel[0]]

        self.controller.select_elements({el})

        if el.rowtype == "Instrument":
            instr_id = el.meta.get("instrument_id")
            self.controller.db.ui_state.active_instrument_id = instr_id

            # automatikus váltás Note-ra
            self.controller.select_rowtype("Note")
            self.rowtype_list.selection_clear(0, "end")
            self.rowtype_list.selection_set(0)

            self.refresh_element_list()

    # ---------- REFRESH ----------

    def refresh_all(self):
        """Frissít minden listát és keyframe nézetet a GUI-ban"""
        self.refresh_track_list()       # Track lista mindig friss
        self.refresh_channel_list()     # Aktív track alapján
        self.refresh_element_list()     # Aktív csatornák + rowtype
        self.refresh_envelope_list()    # Aktív track alapján
        self.refresh_keyframe_views()   # Aktív envelope alapján

    # -------- Track lista --------
    def refresh_track_list(self):
        self.track_list.delete(0, "end")
        rows = self.db.query("SELECT track_id, name FROM track ORDER BY name")
        for t in rows:
            self.track_list.insert("end", (t["track_id"], t["name"]))

    # -------- Channel lista --------
    def refresh_channel_list(self):
        self.channel_list.delete(0, "end")
        track_id = self.db.ui_state.active_track_id
        if not track_id:
            return

        channels = self.controller.track_query.get_channels(track_id)
        for ch in channels:
            self.channel_list.insert("end", ch)

        # Auto select previously selected channels
        selected = self.db.ui_state.selected_channels or set()
        for i, ch in enumerate(channels):
            if ch in selected:
                self.channel_list.selection_set(i)

    # -------- Rowtype --------
    def refresh_rowtype_list(self):
        self.rowtype_list.selection_clear(0, "end")
        rowtype = self.db.ui_state.selected_rowtype
        for i, rt in enumerate(["Note", "Instrument", "Volume", "Effect"]):
            if rt == rowtype:
                self.rowtype_list.selection_set(i)

    # -------- Element lista --------
    def refresh_element_list(self):
        self.element_list.delete(0, "end")
        elements = self.controller.query_elements()
        self._element_objects.clear()
        for el in elements:
            self.element_list.insert("end", el["display_name"])
            self._element_objects.append(el)

    # -------- Envelope lista --------
    def refresh_envelope_list(self):
        self.envelope_listbox.delete(0, "end")
        self._envelope_ids = []

        for env_id, label in self.controller.list_envelopes():
            self.envelope_listbox.insert("end", label)
            self._envelope_ids.append(env_id)

        # Auto select previously active envelope
        active_env = self.db.ui_state.active_envelope_id
        if active_env:
            for i, eid in enumerate(self._envelope_ids):
                if eid == active_env:
                    self.envelope_listbox.selection_set(i)
                    break

    # -------- Keyframe / Preview --------
    def refresh_keyframe_views(self):
        env = self.controller.get_active_envelope()
        if not env:
            self.kf_canvas.delete("all")
            return

        self.kf_graph.redraw(
            points=env["points"],
            duration_ms=env.get("meta", {}).get("duration_ms", 1)
        )

    def draw_preview(self):
        """Preview canvas újrarajzolása"""
        if not self.controller:
            return
        self.kf_graph.redraw()

    # ---------- EVENT HANDLERS ----------

    def on_add_track(self):
        path = filedialog.askopenfilename(title="Select track file")
        if not path:
            return
        self.controller.add_track(path)  # SQL-first insert
        self.refresh_all()

    def on_track_select(self, event):
        sel = self.track_list.curselection()
        if not sel:
            return
        track_id = self.track_list.get(sel[0])[0]
        self.controller.select_track(track_id)
        self.refresh_all()

    def on_channel_select(self, event):
        selected_channels = {int(self.channel_list.get(i)) for i in self.channel_list.curselection()}
        self.controller.select_channels(selected_channels)
        self.refresh_element_list()  # Rowtype + SQL alapján újratöltjük

    def on_rowtype_select(self, event):
        sel = self.rowtype_list.curselection()
        if not sel:
            return
        rowtype = self.rowtype_list.get(sel[0])
        self.controller.select_rowtype(rowtype)
        self.refresh_element_list()

    def on_element_select(self, event):
        sel = self.element_list.curselection()
        if not sel:
            return
        el = self._element_objects[sel[0]]
        self.controller.select_elements({el})

        # Ha Instrument rowtype, váltás Note-ra
        if el["rowtype"] == "Instrument":
            instr_id = el["meta"].get("instrument_id")
            self.db.ui_state.active_instrument_id = instr_id

            self.controller.select_rowtype("Note")
            self.refresh_rowtype_list()
            self.refresh_element_list()

    def on_envelope_select(self, event):
        sel = self.envelope_listbox.curselection()
        if not sel:
            return
        envelope_id = self._envelope_ids[sel[0]]
        self.controller.select_envelope(envelope_id)
        self.refresh_keyframe_views()

    # -------- Segment Manipulátor (stub) --------
    def on_segment_invert(self):
        self.controller.segment_invert_value()
        self.refresh_keyframe_views()

    def on_segment_normalize(self):
        self.controller.segment_normalize()
        self.refresh_keyframe_views()

    def on_segment_clamp(self):
        self.controller.segment_clamp_value(
            min_value=self.clamp_min.get(),
            max_value=self.clamp_max.get()
        )
        self.refresh_keyframe_views()

    def on_segment_mirror_time(self):
        self.controller.segment_mirror_time()
        self.refresh_keyframe_views()

    def on_segment_time_warp(self, factor: float = 1.8):
        self.controller.segment_time_warp(factor=factor)
        self.refresh_keyframe_views()
