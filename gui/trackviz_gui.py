# gui/trackviz_gui.py
import customtkinter as ctk
import tkinter as tk
import os

from pathlib import Path
from tkinter import messagebox, filedialog
from trackviz.core.automation.compiler import AutomationCurveCompiler
from trackviz.core.track_export import export_track_to_json

from trackviz.gui.keyframe.graph import KeyframeGraph
from trackviz.gui.keyframe.editor_controller import KeyframeEditorController
from trackviz.core.keyframe.preset_registry import KeyframePresetRegistry

from trackviz.gui.controller_sql import Controller
from trackviz.gui.ui_state import UIState
from trackviz.app.persistence.sql_db import QueryContext

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class TrackVizGUI(ctk.CTk):
    def __init__(self, *, database, controller):
        super().__init__()
        self.title("TrackViz")
        self.geometry("1300x820")

        # --- UI STATE ---
        self.db = database
        self.controller = controller

        # --- CORE ---
        preset_registry = KeyframePresetRegistry(Path("keyframe_presets.json"))
        preset_registry.load()

        # --- UI ---
        self._build_ui()

        # --- GRAPH ---
        self.preview_graph = KeyframeGraph(self.preview_canvas)
        
        # --- KEYFRAME EDITOR CONTROLLER ---
        self.kf_editor_controller = KeyframeEditorController(gui=self, controller=self.controller)

        # --- INITIALIZÁLÁSOK ---
        self._element_objects: list = []
        self._envelope_ids: list = []  # <--- ide kell!

        # --- EVENTS ---
        self.kf_canvas.bind("<Button-1>", self.kf_editor_controller.on_mouse_down)
        self.kf_canvas.bind("<B1-Motion>", self.kf_editor_controller.on_mouse_drag)
        self.kf_canvas.bind("<ButtonRelease-1>", self.kf_editor_controller.on_mouse_up)
        self.bind("<Delete>", lambda e: self.kf_editor_controller.delete_selected())
        self.protocol("WM_DELETE_WINDOW", self.on_close)
        print("Controller id (GUI):", id(self.controller))

    # ---------------- UI ----------------
    def _build_ui(self):
        root_tabs = ctk.CTkTabview(self)
        root_tabs.pack(fill="both", expand=True, padx=8, pady=8)

        tab_main = root_tabs.add("Main")
        tab_script = root_tabs.add("Script / CLI")

        # ---------------- Main tab ----------------
        main = ctk.CTkFrame(tab_main)
        main.pack(fill="both", expand=True)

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
        
        self.show_implicit_instruments = ctk.BooleanVar(value=self.db.ui_state.show_implicit)
        ctk.CTkCheckBox(
            track_left,
            text="Show implicit instruments",
            variable=self.show_implicit_instruments,
            command=lambda: self.controller.set_show_implicit(
                self.show_implicit_instruments.get()
            )
        ).pack(anchor="w", pady=4)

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
        self.instrument_notes_list.bind("<<ListboxSelect>>", self.on_instrument_list_select)
        
        self.instrument_volumes_list = tk.Listbox(
            self.instrument_tabs.tab("Volumes"),
            selectmode="multiple",
            exportselection=False,
            height=5
        )
        self.instrument_volumes_list.pack(fill="both", expand=True, padx=4, pady=4)
        self.instrument_volumes_list.bind("<<ListboxSelect>>", self.on_instrument_list_select)
        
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
        ctk.CTkButton(list_header, text="Add", width=70, command=self.on_point_add).pack(side="right", padx=2)
        ctk.CTkButton(list_header, text="Edit", width=70, command=self.on_point_edit).pack(side="right", padx=2)
        ctk.CTkButton(list_header, text="Remove", width=70, command=self.on_point_remove).pack(side="right", padx=2)

        self.tpl_listbox = tk.Listbox(tab_list, height=6)
        self.tpl_listbox.pack(fill="x", pady=6)
        self.tpl_listbox.bind("<<ListboxSelect>>", self.on_segment_select)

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
        
        # ---------------- Script / CLI tab ----------------
        self.script_cli_frame = ctk.CTkFrame(tab_script)
        self.script_cli_frame.pack(fill="both", expand=True, padx=6, pady=6)

        # 2 oszlopos grid
        self.script_cli_frame.columnconfigure(0, weight=1)
        self.script_cli_frame.columnconfigure(1, weight=1)
        self.script_cli_frame.rowconfigure(0, weight=1)
        self.script_cli_frame.rowconfigure(1, weight=0)

        # ---- SCRIPT (bal oldal) ----
        ctk.CTkLabel(
            self.script_cli_frame,
            text="Script / Expressions"
        ).grid(row=0, column=0, sticky="w")

        self.script_text = tk.Text(
            self.script_cli_frame,
            bg="#1a1a1a",
            fg="#ffffff",
            insertbackground="#ffffff"
        )
        self.script_text.grid(row=1, column=0, sticky="nsew", padx=(0,6))
        run_btn = ctk.CTkButton(
            self.script_cli_frame,
            text="Run Script",
            command=self.on_run_script
        )
        run_btn.grid(row=2, column=0, sticky="w", pady=(6,0))

        # ---- CLI (jobb oldal) ----
        ctk.CTkLabel(
            self.script_cli_frame,
            text="CLI"
        ).grid(row=0, column=1, sticky="w")

        self.cli_output = tk.Text(
            self.script_cli_frame,
            height=12,
            bg="#111111",
            fg="#00ff00",
            insertbackground="#ffffff",
            state="disabled"
        )
        self.cli_output.grid(row=1, column=1, sticky="nsew")

        self.cli_input = ctk.CTkEntry(self.script_cli_frame)
        self.cli_input.grid(row=2, column=1, sticky="ew", pady=(6,0))

        self.cli_input.bind("<Return>", self._on_cli_enter)
        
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
        
    def on_apply_segment(self):
        sel = self.tpl_listbox.curselection()
        if not sel:
            return

        seg = list(self.controller.segments.values())[sel[0]]
        self.controller.render.apply_segment(seg.segment)
        self.draw_preview()
        
    def on_segment_select(self, event):
        sel = event.widget.curselection()
        if not sel:
            return

        index = sel[0]
        segment_id = self._segment_ids[index]

        self.controller.set_active_segment(segment_id)
        
    def list_segments(self):
        track_id = self._ctx.track_id
        if not track_id:
            return []

        return self.sql_db.query("""
            SELECT segment_id, segment_name
            FROM segment
            WHERE track_id = ?
            ORDER BY segment_id
        """, (track_id,))

    # ---------------- SEGMENT MANIPULÁTOR EVENT HANDLERS ----------------
    def on_segment_invert(self):
        self.controller.segment_invert_value()
        self.refresh_keyframe_views()

    def on_segment_normalize(self):
        self.controller.segment_normalize()
        self.refresh_keyframe_views()

    def on_segment_clamp(self):
        min_val = self.clamp_min.get()
        max_val = self.clamp_max.get()
        self.controller.segment_clamp_value(min_val, max_val)
        self.refresh_keyframe_views()

    def on_segment_mirror_time(self):
        self.controller.segment_mirror_time()
        self.refresh_keyframe_views()

    def on_segment_time_warp(self):
        factor = 1.8  # vagy lehet slider alapján
        self.controller.segment_time_warp(factor)
        self.refresh_keyframe_views()

    def on_bpm_snap_change(self):
        bpm = self.bpm_var.get()
        print(f"[GUI] BPM Snap changed to {bpm}")
        # Controller hook, ha később lesz implementálva

    # ---------------- BIND EVENTS ----------------
    def _bind_events(self):
        self.track_list.bind("<<ListboxSelect>>", self.on_track_select)
        self.channel_list.bind("<<ListboxSelect>>", self.on_channel_select)
        self.rowtype_list.bind("<<ListboxSelect>>", self.on_rowtype_select)
        self.element_list.bind("<<ListboxSelect>>", self.on_element_select)
        self.envelope_listbox.bind("<<ListboxSelect>>", self.on_envelope_select)

    # ---------------- EXPORT ----------------
    def export_track_json(self):
        track_id = self.db.ui_state.active_track_id
        if not track_id:
            messagebox.showwarning("Nincs track", "Nincs kiválasztott track.")
            return
        path = filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("JSON", "*.json")])
        if not path:
            return
        export_track_to_json(self.db.tracks.get(track_id), path)
        messagebox.showinfo("Kész", f"Exportálva:\n{path}")

    # ---------------- REFRESH FUNCTIONS ----------------
    def refresh_all(self):
        """Minden UI elemet a Controller QueryContext-je alapján frissítünk"""
        self.refresh_track_list()
        self.refresh_channel_list()
        self.refresh_rowtype_list()
        self.refresh_element_list()
        self.refresh_envelope_list()
        self.refresh_keyframe_views()

    def refresh_track_list(self):
        self.track_list.delete(0, "end")
        for track in self.controller.get_all_tracks():
            self.track_list.insert("end", (track["track_id"], track["name"]))
        # Aktív track kijelölése _ctx alapján
        if self.controller._ctx.track_id:
            for i, t in enumerate(self.track_list.get(0, "end")):
                if t[0] == self.controller._ctx.track_id:
                    self.track_list.selection_set(i)

    def refresh_channel_list(self):
        self.channel_list.delete(0, "end")
        if not self.controller._ctx.track_id:
            return
        for ch in self.controller.track_query.get_channels(self.controller._ctx.track_id):
            self.channel_list.insert("end", ch)
        # Aktív csatornák kijelölése
        for i, ch in enumerate(self.channel_list.get(0, "end")):
            if ch in self.controller._ctx.selected_channels:
                self.channel_list.selection_set(i)

    def refresh_rowtype_list(self):
        self.rowtype_list.selection_clear(0, "end")
        rowtypes = ["Note", "Instrument", "Volume", "Effect"]
        if self.controller._ctx.selected_rowtype:
            for i, r in enumerate(rowtypes):
                if r == self.controller._ctx.selected_rowtype:
                    self.rowtype_list.selection_set(i)

    # ----------------- REFRESH ELEMENTS -----------------
    def refresh_element_list(self):
        """Frissíti az element listát a Controller get_visible_elements-je alapján"""

        self.element_list.delete(0, "end")
        self._element_objects.clear()

        elements = self.controller.get_visible_elements()
        if not elements:
            print("[DEBUG] refresh_element_list(): No elements to show")
            return

        # ----------------------------
        # SELECT MODE BEÁLLÍTÁSA
        # ----------------------------
        rowtype = elements[0]["rowtype"]

        if rowtype == "Instrument":
            self.element_list.config(selectmode="browse")
        else:
            # Note / Volume / Effect
            self.element_list.config(selectmode="extended")

        for el in elements:
            self.element_list.insert("end", el["display_name"])
            self._element_objects.append(el)

        print(f"[DEBUG] refresh_element_list(): {len(elements)} elements loaded")
        
    def refresh_segment_list(self):
        self.tpl_listbox.delete(0, "end")
        self._segment_ids.clear()

        for seg_id, name in self.controller.list_segments():
            self.tpl_listbox.insert("end", name or f"Segment {seg_id}")
            self._segment_ids.append(seg_id)
    # ----------------- ELEMENT SELECT -----------------
    def on_element_select(self, event):
        sels = self.element_list.curselection()
        if not sels:
            return

        first_el = self._element_objects[sels[0]]
        rowtype = first_el["rowtype"]

        # ----------------------------
        # INSTRUMENT (single select)
        # ----------------------------
        if rowtype == "Instrument":
            instrument_id = first_el["instrument_id"]
            self.controller.set_active_instrument(instrument_id)

            print(f"[DEBUG] Active instrument: {instrument_id}")

            self._refresh_instrument_lists()
            return

        # ----------------------------
        # NOTE / VOLUME / EFFECT
        # ----------------------------
        event_ids = set()

        for idx in sels:
            el = self._element_objects[idx]
            event_ids.update(el["event_ids"])

        self.controller.build_render_from_event_ids(event_ids=event_ids, rowtype=rowtype)

        print(f"[DEBUG] Render from {len(event_ids)} events")
        
    def on_instrument_list_select(self, event):
        widget = event.widget

        if widget == self.instrument_notes_list:
            objs = self._instrument_notes_objects
        elif widget == self.instrument_volumes_list:
            objs = self._instrument_volumes_objects
        else:
            return

        sels = widget.curselection()
        if not sels:
            return

        event_ids = set()
        for idx in sels:
            event_ids.update(objs[idx]["event_ids"])

        self.controller.build_render_from_event_ids(event_ids=event_ids, rowtype=rowtype)

    def _refresh_instrument_lists(self):
        notes = self.controller.get_instrument_notes()
        volumes = self.controller.get_instrument_volumes()

        self.instrument_notes_list.delete(0, "end")
        for n in notes:
            self.instrument_notes_list.insert("end", n["display_name"])

        self.instrument_volumes_list.delete(0, "end")
        for v in volumes:
            self.instrument_volumes_list.insert("end", v["display_name"])
            
    def refresh_instrument_sub_lists(self):
        self.instrument_notes_list.delete(0, "end")
        self.instrument_volumes_list.delete(0, "end")

        events = self.controller.get_selected_events()

        for ev in events:
            label = f'{ev["human"]} @ {ev["time_seconds"]:.2f}s'
            if ev["rowtype"] == "Note":
                self.instrument_notes_list.insert("end", label)
            elif ev["rowtype"] == "Volume":
                self.instrument_volumes_list.insert("end", label)
                
    def refresh_instrument_notes_list(self):
        self.instrument_notes_list.delete(0, "end")
        self._instrument_notes_objects.clear()

        notes = self.controller.get_instrument_notes()
        for el in notes:
            self.instrument_notes_list.insert("end", el["display_name"])
            self._instrument_notes_objects.append(el)
            
    def refresh_instrument_volumes_list(self):
        self.instrument_volumes_list.delete(0, "end")
        self._instrument_volumes_objects.clear()

        vols = self.controller.get_instrument_volumes()
        for el in vols:
            self.instrument_volumes_list.insert("end", el["display_name"])
            self._instrument_volumes_objects.append(el)
            
    def refresh_segment_point_list(self):
        self.point_listbox.delete(0, "end")
        self._segment_point_ids.clear()

        seg_id = self.controller._ctx.active_segment_id
        if not seg_id:
            return

        rows = self.controller.segment_service.load_segment_points(seg_id)

        for r in rows:
            label = f"{r['time_ms']} ms → {r['value']:.3f}"
            self.point_listbox.insert("end", label)
            self._segment_point_ids.append(r["point_id"])

    def refresh_envelope_list(self):
        self.envelope_listbox.delete(0, "end")
        self._envelope_ids.clear()
        for env_id, label in self.controller.list_envelopes():
            self.envelope_listbox.insert("end", label)
            self._envelope_ids.append(env_id)

    def refresh_keyframe_views(self):
        env = self.controller.get_active_envelope()
        self.kf_canvas.delete("all")
        if env:
            self.kf_graph.redraw(points=env["points"], duration_ms=env.get("meta", {}).get("duration_ms", 1))
    # ---------------- EVENTS ----------------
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
        self.debug_element_loading()  # ✅ debug
    def on_channel_select(self, event):
        selected_channels = {int(self.channel_list.get(i)) for i in self.channel_list.curselection()}
        self.controller.select_channels(selected_channels)
        self.refresh_element_list()
        self.debug_element_loading()  # ✅ debug
    def on_rowtype_select(self, event):
        sel = self.rowtype_list.curselection()
        if not sel:
            return
        rowtype = self.rowtype_list.get(sel[0])
        self.controller.select_rowtype(rowtype)
        self.refresh_element_list()
        self.debug_element_loading()  # ✅ debug
        
    def on_envelope_select(self, event):
        sel = self.envelope_listbox.curselection()
        if not sel:
            return
        env_id = self._envelope_ids[sel[0]]
        self.controller.select_envelope(env_id)
        self.refresh_keyframe_views()
        
    def on_close(self):
        db_path = "trackviz.db"

        try:
            # ❗ Close SQL connection first
            if hasattr(self, "controller") and hasattr(self.controller, "sql_db"):
                self.controller.sql_db.close()

            # ❗ Ezután lehet törölni
            if os.path.exists(db_path):
                os.remove(db_path)
                print("[TrackVizGUI] trackviz.db deleted on exit")
        except Exception as e:
            print(f"[TrackVizGUI] Failed to delete DB: {e}")

        self.destroy()
        
    def on_point_add(self):
        seg_id = self.controller._ctx.active_segment_id
        if not seg_id:
            return

        # ask user
        t = simpledialog.askfloat("Add Point", "Time (ms):")
        if t is None:
            return

        val = simpledialog.askfloat("Add Point", "Value:")
        if val is None:
            return

        # service call
        self.controller.add_segment_point(seg_id, t, val)
        self.refresh_segment_point_list()
        self.draw_preview()   # optional preview refresh

    def on_point_edit(self):
        sel = self.point_listbox.curselection()
        if not sel:
            return

        idx = sel[0]
        pid = self._segment_point_ids[idx]

        # current values from list
        text = self.point_listbox.get(idx)
        # assume "TIME ms -> VAL", e.g. "100 ms → 0.75"
        parts = text.replace("ms", "").split("→")
        cur_time = float(parts[0].strip())
        cur_val  = float(parts[1].strip())

        t = simpledialog.askfloat("Edit Point", "Time (ms):", initialvalue=cur_time)
        if t is None:
            return

        val = simpledialog.askfloat("Edit Point", "Value:", initialvalue=cur_val)
        if val is None:
            return

        # service call
        self.controller.edit_segment_point(pid, t, val)
        self.refresh_segment_point_list()
        self.draw_preview()   # optional preview refresh

    def on_point_remove(self):
        sel = self.point_listbox.curselection()
        if not sel:
            return

        idx = sel[0]
        pid = self._segment_point_ids[idx]

        confirm = messagebox.askyesno("Remove Point", "Delete selected point?")
        if not confirm:
            return

        self.controller.remove_segment_point(pid)
        self.refresh_segment_point_list()
        self.draw_preview()   # optional preview refresh


    # ---------------- RENDER/PREVIEW ----------------        
    def draw_preview(self):
        points = self.controller.get_preview_points()
        if not points:
            self.preview_canvas.delete("all")
            return

        # teljes időtartam (sec-ben)
        duration = max(p.time_ms for p in points)

        self.preview_graph.redraw(
            points=points,
            duration_ms=max(p.time_ms for p in points)
        )
    # ---------------- SCRIPT/CLI ----------------        
    def _on_cli_enter(self, event=None):
        cmd = self.cli_input.get().strip()
        if not cmd:
            return

        self.cli_input.delete(0, "end")

        result = self.controller.get_cli().execute(cmd)

        self.cli_output.configure(state="normal")
        self.cli_output.insert("end", f"> {cmd}\n{result}\n")
        self.cli_output.configure(state="disabled")
        self.cli_output.see("end")

    def _append_output(self, text: str):
        self.script_output.configure(state="normal")
        self.script_output.insert("end", text + "\n")
        self.script_output.see("end")
        self.script_output.configure(state="disabled")

    def on_run_script(self):
        script = self.script_text.get("1.0", "end").strip()
        if not script:
            return

        results = self.controller.run_script(script)

        self.cli_output.configure(state="normal")
        self.cli_output.delete("1.0", "end")

        for line in results:
            self.cli_output.insert("end", line + "\n")

        self.cli_output.configure(state="disabled")
    
    # debug hook
    def debug_element_loading(self):
        ctx = self.controller._ctx
        print("\n=== DEBUG ELEMENT LOADING ===")
        print("Active track_id:", ctx.track_id)
        print("Selected channels:", ctx.selected_channels)
        print("Selected rowtype:", ctx.selected_rowtype)
        print("Show implicit:", ctx.show_implicit)
        print("Selected elements:", ctx.selected_elements)

        if not ctx.track_id:
            print("[DEBUG] No active track, cannot query elements.")
            return

        # Csatornák a DB-ben
        channels_in_db = self.controller.track_query.get_channels(ctx.track_id)
        print("Channels available in DB:", channels_in_db)

        # Lekérdezett elemek
        elements = self.controller.get_visible_elements()
        print("Elements returned by query_elements():")
        if not elements:
            print("  [DEBUG] No elements returned!")
        for el in elements:
            print(" -", el)

        # Példa 5 sor az event táblából
        sql_rows = self.controller.sql_db.query(
            "SELECT * FROM event WHERE track_id = ? LIMIT 5", (ctx.track_id,)
        )
        print("Sample rows from event table:")
        for r in sql_rows:
            print(r)

        print("=== END DEBUG ===\n")

