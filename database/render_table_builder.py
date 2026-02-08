# database/render_table_builder.py

from dataclasses import dataclass
from typing import Optional

from trackviz.database.database import (
    RenderTable,
    UIState,
    SelObjTable,
)

@dataclass
class RenderTableBuilder:
    """
    GUI selection → RenderTable (DB only, no rendering)
    """

    render_id_counter: int = 0

    def build(
        self,
        *,
        ui: UIState,
        selected_object: SelObjTable,
        track_id: int,
        segment_id: int,
        param_op_id: int,
    ) -> Optional[RenderTable]:

        # --- VALIDATION ---
        if not selected_object.object_id:
            return None

        if not selected_object.selected_attr:
            return None

        if ui.active_track_id is None:
            return None

        # --- ID ---
        self.render_id_counter += 1

        # --- BUILD ---
        return RenderTable(
            render_id=self.render_id_counter,
            track_id=track_id,
            segment_id=segment_id,
            param_op_id=param_op_id,
            obj_id=selected_object.object_id,

            # TIMELINE SELECTOR (EZ A LÉNYEG!)
            channel=(
                next(iter(ui.selected_channels))
                if ui.selected_channels else None
            ),
            note=None,           # GUI-ból később
            instrument_id=None,  # GUI-ból később
            effect=None,         # GUI-ból később

            meta={
                "source": "gui",
                "attribute": selected_object.selected_attr,
            }
        )
