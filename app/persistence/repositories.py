# database/database.py
from dataclasses import dataclass, field
from typing import Optional, List, Set

# --- UIState class ---
class UIState:
    """
    GUI-first állapotmodell.
    CLI csak aliasokon keresztül olvas.
    """

    def __init__(self):
        # --- primary GUI state ---
        self.state_id = 1

        self.active_track_id = None
        self.active_segment_id = None
        self.active_envelope_id = None
        self.active_instrument_id = None

        self.show_implicit = False

        # JSON stringek (GUI így használja)
        self.selected_channels = "[]"
        self.selected_rowtype = None
        self.selected_elements = "[]"

    # -------------------------------------------------
    # CLI ALIASOK (READ-ONLY)
    # -------------------------------------------------
    @property
    def track_id(self):
        return self.active_track_id

    @property
    def segment_id(self):
        return self.active_segment_id

    @property
    def envelope_id(self):
        return self.active_envelope_id

    @property
    def instrument_id(self):
        return self.active_instrument_id
        
# --- QueryContext ---
@dataclass
class QueryContext:
    # --- active selections ---
    track_id: Optional[int] = None
    active_segment_id: Optional[int] = None
    active_envelope_id: Optional[int] = None
    active_instrument_id: Optional[int] = None

    # --- ui flags ---
    show_implicit: bool = False

    # --- selections ---
    selected_channels: List[int] = None
    selected_rowtype: Optional[str] = None
    selected_elements: List[int] = None

def build_query_context(ui_state: UIState) -> QueryContext:
    return QueryContext(
        track_id=ui_state.active_track_id,
        active_envelope_id=ui_state.active_envelope_id,
        active_instrument_id=ui_state.active_instrument_id,
        selected_channels=set(ui_state.selected_channels),
        selected_rowtype=ui_state.selected_rowtype,
        show_implicit=ui_state.show_implicit,
        selected_elements=set(ui_state.selected_elements)
    )


# --- Database ---
class Database:
    def __init__(self):
        self.ui_state = UIState()
