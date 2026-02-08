# core/event/query.py
from trackviz.core.event.normalizer import EventNormalizer
from trackviz.core.event.instrument_memory import resolve_instrument_memory
from trackviz.core.event.filter import iter_filtered_events
from trackviz.core.event.facets import build_event_facets

def query_events(track, spec: EventFilterSpec):
    events = EventNormalizer.normalize(track.events)
    events = resolve_instrument_memory(events)

    filtered = list(iter_filtered_events(events, spec))
    facets = build_event_facets(filtered)

    return filtered, facets
