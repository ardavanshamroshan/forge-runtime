from __future__ import annotations

from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import TypeVar

from forge_runtime.events.event import Event

E = TypeVar("E", bound=Event)
Handler = Callable[[E], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._handlers: dict[type[Event], list[Handler[Event]]] = defaultdict(list)

    def listen(self, event_type: type[E], handler: Handler[E]) -> None:
        self._handlers[event_type].append(handler)  # type: ignore[arg-type]

    async def dispatch(self, event: Event) -> None:
        for handler in list(self._handlers.get(type(event), [])):
            await handler(event)


async def dispatch(event: Event) -> None:
    from forge_runtime.container import Container

    bus: EventBus = Container.instance().make("event_bus")
    await bus.dispatch(event)
