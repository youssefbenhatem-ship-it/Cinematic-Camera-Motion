
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from transitions.preset_manager import PresetManager

from transitions.zoom_push import ZoomPushEngine
from transitions.vertical_dive import VerticalDiveEngine
from transitions.fpv_drone import FPVDroneEngine
from transitions.orbit_360 import Orbit360Engine
from transitions.roll_spiral import RollSpiralEngine


@dataclass
class RenderCameraState:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    zoom: float = 1.0
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    blur: float = 0.0
    shake: float = 0.0
    focus: float = 0.0
    impact: float = 0.0


class EngineRegistry:
    """
    Central registry for all cinematic camera engines.
    """

    def __init__(self):
        self.presets = PresetManager()

        self.engines = {
            "zoom_push": ZoomPushEngine(),
            "vertical_dive": VerticalDiveEngine(),
            "fpv_drone": FPVDroneEngine(),
            "orbit_360": Orbit360Engine(),
            "roll_spiral": RollSpiralEngine(),
        }

    def available_engines(self) -> list[str]:
        return sorted(self.engines.keys())

    def available_presets(self) -> list[str]:
        return self.presets.list_presets()

    @staticmethod
    def _read(obj: Any, name: str, default: float) -> float:
        value = getattr(obj, name, default)

        try:
            return float(value)
        except (TypeError, ValueError):
            return default

    def sample(
        self,
        preset_name: str,
        progress: float,
    ) -> RenderCameraState:

        if not 0.0 <= progress <= 1.0:
            raise ValueError(
                "Progress must be between 0 and 1."
            )

        preset = self.presets.get(preset_name)

        if preset.engine not in self.engines:
            raise KeyError(
                f"Engine not registered: {preset.engine}"
            )

        engine = self.engines[preset.engine]

        # ZoomPush uses evaluate(), while the other
        # engines use sample().
        if preset.engine == "zoom_push":
            frame = engine.evaluate(
                preset.transition,
                progress,
            )

            offset = frame.offset

            return RenderCameraState(
                x=self._read(offset, "x", 0.0),
                y=self._read(offset, "y", 0.0),
                z=self._read(offset, "z", 0.0),
                zoom=self._read(offset, "zoom", 1.0),
                yaw=self._read(offset, "yaw", 0.0),
                pitch=self._read(offset, "pitch", 0.0),
                roll=self._read(offset, "roll", 0.0),
                blur=self._read(frame, "motion_blur", 0.0),
                impact=self._read(frame, "impact", 0.0),
            )

        frame = engine.sample(
            preset.transition,
            progress,
        )

        return RenderCameraState(
            x=self._read(frame, "x", 0.0),
            y=self._read(frame, "y", 0.0),
            z=self._read(frame, "z", 0.0),
            zoom=self._read(frame, "zoom", 1.0),
            yaw=self._read(frame, "yaw", 0.0),
            pitch=self._read(frame, "pitch", 0.0),
            roll=self._read(
                frame,
                "roll",
                self._read(frame, "rotation", 0.0),
            ),
            blur=self._read(
                frame,
                "blur",
                self._read(frame, "motion_blur", 0.0),
            ),
            shake=self._read(frame, "shake", 0.0),
            focus=self._read(
                frame,
                "focus",
                self._read(frame, "focus_y", 0.0),
            ),
            impact=self._read(frame, "impact", 0.0),
        )


if __name__ == "__main__":
    registry = EngineRegistry()

    print("CINEMATIC ENGINE REGISTRY")
    print("=========================")

    print("\nRegistered engines:")

    for name in registry.available_engines():
        print(f" - {name}")

    print("\nRegistered presets:")

    for name in registry.available_presets():
        print(f" - {name}")

    print("\nTesting ORBIT_360:")

    state = registry.sample(
        "ORBIT_360",
        0.5,
    )

    print(state)
