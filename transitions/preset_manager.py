
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


@dataclass(frozen=True)
class TransitionPreset:
    name: str
    engine: str
    transition: str
    duration: float = 1.5
    settings: dict[str, Any] = field(default_factory=dict)


class PresetManager:
    def __init__(self):
        self._presets: dict[str, TransitionPreset] = {}
        self._register_defaults()

    def register(self, preset: TransitionPreset) -> None:
        key = preset.name.upper()

        if key in self._presets:
            raise ValueError(
                f"Preset already exists: {key}"
            )

        if preset.duration <= 0:
            raise ValueError(
                "Preset duration must be positive."
            )

        self._presets[key] = preset

    def get(self, name: str) -> TransitionPreset:
        key = name.upper()

        if key not in self._presets:
            raise KeyError(
                f"Unknown transition preset: {name}"
            )

        return self._presets[key]

    def list_presets(self) -> list[str]:
        return sorted(self._presets.keys())

    def remove(self, name: str) -> None:
        key = name.upper()

        if key not in self._presets:
            raise KeyError(key)

        del self._presets[key]

    def _register_defaults(self) -> None:
        presets = [
            TransitionPreset(
                "HOLLYWOOD_PUSH",
                "zoom_push",
                "cinematic_push_in",
                1.5,
                {"intensity": 1.0},
            ),
            TransitionPreset(
                "CRASH_ZOOM",
                "zoom_push",
                "crash_zoom",
                0.7,
                {"intensity": 1.4},
            ),
            TransitionPreset(
                "FPV_DIVE",
                "fpv_drone",
                "fpv_dive_bomb",
                1.8,
                {"speed": 1.5},
            ),
            TransitionPreset(
                "ORBIT_360",
                "orbit_360",
                "orbit_360_reveal",
                2.0,
                {"rotation": 360},
            ),
            TransitionPreset(
                "BARREL_ROLL",
                "roll_spiral",
                "barrel_roll",
                1.2,
                {"rotation": 360},
            ),
            TransitionPreset(
                "VERTICAL_DIVE",
                "vertical_dive",
                "vertical_dive",
                1.5,
                {"intensity": 1.2},
            ),
            TransitionPreset(
                "DOLLY_ZOOM",
                "zoom_push",
                "dolly_zoom",
                1.8,
                {"intensity": 1.0},
            ),
            TransitionPreset(
                "DRONE_ORBIT",
                "fpv_drone",
                "drone_orbit_reveal",
                2.0,
                {"speed": 1.0},
            ),
        ]

        for preset in presets:
            self.register(preset)


if __name__ == "__main__":
    manager = PresetManager()

    print("Available cinematic presets:")

    for name in manager.list_presets():
        preset = manager.get(name)

        print(
            f"{name}: "
            f"{preset.transition} "
            f"({preset.duration}s)"
        )
