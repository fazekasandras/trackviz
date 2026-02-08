from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Dict, Callable, Any

class StateChangeEvent(Enum):
    """State változás események"""
    TRACK_LOADED = "track_loaded"
    TRACK_CHANGED = "track_changed"
    SEGMENT_SELECTED = "segment_selected"
    SEGMENT_MODIFIED = "segment_modified"
    CHANNEL_CHANGED = "channel_changed"
    FILTER_CHANGED = "filter_changed"


@dataclass
class AppState:
    """Központi alkalmazás állapot"""
    track_id: Optional[int] = None
    track_name: Optional[str] = None
    
    segment_id: Optional[int] = None
    segment_name: Optional[str] = None
    
    envelope_id: Optional[int] = None
    instrument_id: Optional[int] = None
    
    selected_channels: List[int] = field(default_factory=list)
    selected_rowtype: Optional[str] = None
    selected_elements: List[str] = field(default_factory=list)
    
    show_implicit: bool = False
    
    # Observer subscribers
    _observers: Dict[StateChangeEvent, List[Callable]] = field(
        default_factory=lambda: {event: [] for event in StateChangeEvent}
    )
    
    def subscribe(self, event: StateChangeEvent, callback: Callable):
        """Subscribe to state changes"""
        self._observers[event].append(callback)
    
    def notify(self, event: StateChangeEvent, data: Any = None):
        """Notify observers of state change"""
        for callback in self._observers[event]:
            callback(data)


