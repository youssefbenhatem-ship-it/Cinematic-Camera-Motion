
from __future__ import annotations

import json
import logging
import traceback

from datetime import datetime, timezone
from pathlib import Path
from logging.handlers import RotatingFileHandler


class CinematicLogger:

    def __init__(
        self,
        name="CinematicEngineX",
        log_dir="logs",
        max_bytes=5 * 1024 * 1024,
        backup_count=5,
    ):
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.DEBUG)
        self.logger.propagate = False

        if not self.logger.handlers:

            file_handler = RotatingFileHandler(
                self.log_dir / "cinematic_engine.log",
                maxBytes=max_bytes,
                backupCount=backup_count,
                encoding="utf-8",
            )

            console_handler = logging.StreamHandler()

            formatter = logging.Formatter(
                "%(asctime)s | %(levelname)s | %(message)s"
            )

            file_handler.setFormatter(formatter)
            console_handler.setFormatter(formatter)

            self.logger.addHandler(file_handler)
            self.logger.addHandler(console_handler)

        self.event_file = (
            self.log_dir / "events.jsonl"
        )

    def info(self, message):
        self.logger.info(message)

    def warning(self, message):
        self.logger.warning(message)

    def error(self, message):
        self.logger.error(message)

    def debug(self, message):
        self.logger.debug(message)

    def exception(self, message):
        self.logger.error(
            message + "\n" + traceback.format_exc()
        )

    def event(self, event_name, **details):
        record = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            "event": event_name,
            "details": details,
        }

        with self.event_file.open(
            "a",
            encoding="utf-8",
        ) as file:
            file.write(
                json.dumps(
                    record,
                    ensure_ascii=False,
                    default=str,
                ) + "\n"
            )

    def render_started(
        self,
        transition_name,
        duration,
    ):
        self.info(
            f"Render started: {transition_name}"
        )

        self.event(
            "render_started",
            transition=transition_name,
            duration=duration,
        )

    def render_completed(
        self,
        transition_name,
        output_path,
        elapsed_seconds,
    ):
        self.info(
            f"Render completed: {transition_name}"
        )

        self.event(
            "render_completed",
            transition=transition_name,
            output=output_path,
            elapsed_seconds=elapsed_seconds,
        )

    def render_failed(
        self,
        transition_name,
        error,
    ):
        self.error(
            f"Render failed: {transition_name} - {error}"
        )

        self.event(
            "render_failed",
            transition=transition_name,
            error=str(error),
        )


# ============================================================
# GLOBAL LOGGER
# ============================================================

cinematic_logger = CinematicLogger()


if __name__ == "__main__":

    cinematic_logger.info(
        "Cinematic Engine X initialized."
    )

    cinematic_logger.event(
        "engine_initialized",
        version="1.0.0",
    )

    cinematic_logger.warning(
        "Test warning message."
    )

    print("Logger test completed.")
