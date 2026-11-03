from __future__ import annotations

import logging

from forge_runtime.provider import Provider


class LoggingServiceProvider(Provider):
    provider_key = "logging"

    def register(self) -> None:
        level_name = str(self.config.get("level", "INFO")).upper()
        level = getattr(logging, level_name, logging.INFO)
        logging.basicConfig(
            level=level,
            format=self.config.get(
                "format",
                "%(asctime)s %(levelname)s [%(name)s] %(message)s",
            ),
            force=bool(self.config.get("force", True)),
        )
        self.app.bind("logger", logging.getLogger(self.config.get("name", "app")))
