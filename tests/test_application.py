from fastapi.testclient import TestClient

from forge_runtime import Application, Provider
from forge_runtime.providers import FastAPIProvider, LoggingProvider


class EchoProvider(Provider):
    def register(self) -> None:
        self.app.bind("echo", self.config.get("message", "hi"))


def test_application_boots_providers() -> None:
    app = Application(
        providers=[
            LoggingProvider,
            (EchoProvider, {"message": "pong"}),
            (
                FastAPIProvider,
                {
                    "title": "Test",
                    "version": "0.0.1",
                },
            ),
        ],
    )
    assert app.make("echo") == "pong"
    assert app.fastapi.title == "Test"

    client = TestClient(app.fastapi)
    response = client.get("/openapi.json")
    assert response.status_code == 200
