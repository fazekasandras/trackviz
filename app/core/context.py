from dataclasses import dataclass
from typing import Any, Callable, Optional

from trackviz.app.core.state import AppState


@dataclass
class CLIContext:
    state: AppState
    sql_db: Any
    bind_service: Any
    track_query: Any
    preset_loader: Any
    output_callback: Optional[Callable[[str], None]] = None

    def output(self, message: str):
        if self.output_callback:
            self.output_callback(message)
        else:
            print(message)
