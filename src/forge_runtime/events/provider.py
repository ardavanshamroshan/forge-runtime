from __future__ import annotations

from forge_runtime.events.bus import EventBus
from forge_runtime.provider import Provider


class EventBusServiceProvider(Provider):
    provider_key = "event_bus"

    def register(self) -> None:
        self.app.singleton("event_bus", EventBus())
