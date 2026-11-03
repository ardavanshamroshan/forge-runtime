from dataclasses import dataclass

import pytest

from forge_runtime import Application, Event, EventBusProvider
from forge_runtime.container import Container
from forge_runtime.events import EventBus, dispatch


@dataclass(frozen=True, slots=True, kw_only=True)
class SampleEvent(Event):
    value: str


def test_event_bus_dispatches_to_listener() -> None:
    app = Application(providers=[EventBusProvider])
    bus: EventBus = app.make("event_bus")
    seen: list[str] = []

    async def on_sample(event: SampleEvent) -> None:
        seen.append(event.value)

    bus.listen(SampleEvent, on_sample)

    import asyncio

    asyncio.run(bus.dispatch(SampleEvent(value="ping")))
    assert seen == ["ping"]


@pytest.mark.asyncio
async def test_dispatch_helper_uses_container() -> None:
    Application(providers=[EventBusProvider])
    seen: list[str] = []
    bus: EventBus = Container.instance().make("event_bus")

    async def on_sample(event: SampleEvent) -> None:
        seen.append(event.value)

    bus.listen(SampleEvent, on_sample)
    await dispatch(SampleEvent(value="pong"))
    assert seen == ["pong"]
