# core/state.py
class AppState:
    def __init__(self):
        self.listeners = []

    def subscribe(self, fn):
        self.listeners.append(fn)

    def notify(self, event, payload=None):
        for fn in self.listeners:
            fn(event, payload)



class UIState:
    def __init__(self):
        self.data = {}
