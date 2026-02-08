# core/query/services/channel.py
from trackviz.core.query.context import QueryContext

class ChannelQuery:
    def __init__(self, database):
        self.db = database

    def list(self, ctx: QueryContext) -> list[int]:
        track = self.db.tracks.get(ctx.track_id)
        if not track:
            return []

        # UI human-index (1-based)
        return list(range(1, track.max_channels + 1))
