# core/track2json.py

from pathlib import Path
import json
from trackviz.core.it_parser import parse_it

def parse_track(path):
    parsed = parse_it(path)

    return {
        "name": parsed.get("name"),
        "mod": {
            "patterns": parsed.get("patterns"),
            "channels": None
        },
        "events": parsed.get("events", []),
        "it_file": parsed
    }

