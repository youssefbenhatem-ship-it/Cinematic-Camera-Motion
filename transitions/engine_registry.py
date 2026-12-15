
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from transitions.preset_manager import PresetManager

from transitions.zoom_push import ZoomPushEngine
from transitions.vertical_dive import VerticalDiveEngine
from transitions.fpv_drone import FPVDroneEngine
from transitions.orbit_360 import Orbit360Engine
from transitions.roll_spiral import RollSpiralEngine

from motion.camera_rig import (
    CinematicCameraRig,
    CameraRigConfig,
    CameraRigState,
)

from motion.camera_physics import Vector3


# ============================================================
# RENDER CAMERA STATE
# ============================================================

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


# ============================================================
# CINEMATIC ENGINE REGISTRY
# ============================================================

class EngineRegistry:
    """
    Central integration layer.

    Responsibilities:
    - Register cinematic transition engines.
    - Resolve transition presets.
    - Sample camera motion.
    - Drive the cinematic camera rig.
    """

    def __init__(
        self,
        rig_config=None,
        physics_config=None,
    ):

        self.presets = PresetManager()

        self.engines = {
            "zoom_push": ZoomPushEngine(),
            "vertical_dive": VerticalDiveEngine(),
            "fpv_drone": FPVDroneEngine(),
            "orbit_360": Orbit360Engine(),
            "roll_spiral": RollSpiralEngine(),
        }

        self.camera_rig = CinematicCameraRig(
            config=rig_config or CameraRigConfig(),
            physics_config=physics_config,
        )

        self.current_preset = None

    # ========================================================
    # REGISTRY INFORMATION
    # ========================================================

    def available_engines(self) -> list[str]:

        return sorted(self.engines.keys())

    def available_presets(self) -> list[str]:

        return self.presets.list_presets()

    # ========================================================
    # SAFE FRAME READER
    # ========================================================

    @staticmethod
    def _read(
        obj: Any,
        name: str,
        default: float = 0.0,
    ) -> float:

        value = getattr(obj, name, default)

        try:
            result = float(value)

            if result != result:
                return default

            if result in (float("inf"), float("-inf")):
                return default

            return result

        except (TypeError, ValueError, OverflowError):
            return default

    # ========================================================
    # FRAME CONVERSION
    # ========================================================

    def _convert_zoom_frame(self, frame):

        offset = getattr(frame, "offset", None)

        return RenderCameraState(
            x=self._read(offset, "x", 0.0),
            y=self._read(offset, "y", 0.0),
            z=self._read(offset, "z", 0.0),

            zoom=self._read(offset, "zoom", 1.0),

            yaw=self._read(offset, "yaw", 0.0),
            pitch=self._read(offset, "pitch", 0.0),
            roll=self._read(offset, "roll", 0.0),

            blur=self._read(frame, "motion_blur", 0.0),
            shake=self._read(frame, "shake", 0.0),
            focus=self._read(frame, "focus", 0.0),
            impact=self._read(frame, "impact", 0.0),
        )

    def _convert_standard_frame(self, frame):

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

    # ========================================================
    # SAMPLE TRANSITION
    # ========================================================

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

        engine_name = preset.engine

        if engine_name not in self.engines:
            raise KeyError(
                f"Engine not registered: {engine_name}"
            )

        engine = self.engines[engine_name]

        if engine_name == "zoom_push":

            frame = engine.evaluate(
                preset.transition,
                progress,
            )

            return self._convert_zoom_frame(frame)

        frame = engine.sample(
            preset.transition,
            progress,
        )

        return self._convert_standard_frame(frame)

    # ========================================================
    # CONNECT TRANSITION TO CAMERA RIG
    # ========================================================

    def drive_camera(
        self,
        preset_name: str,
        progress: float,
        dt: float = 1.0 / 60.0,
    ) -> CameraRigState:

        """
        Sample a transition and apply its camera parameters
        to CinematicCameraRig.

        The rig then applies smoothing and physics.
        """

        if dt <= 0 or dt > 0.1:
            raise ValueError(
                "dt must be between 0 and 0.1 seconds."
            )

        state = self.sample(
            preset_name,
            progress,
        )

        self.current_preset = preset_name

        # Position
        self.camera_rig.move_to(
            Vector3(
                state.x,
                state.y,
                state.z,
            )
        )

        # Rotation
        self.camera_rig.set_rotation(
            pitch=state.pitch,
            yaw=state.yaw,
            roll=state.roll,
        )

        # Zoom
        self.camera_rig.set_zoom(
            max(0.1, state.zoom)
        )

        # Update camera physics and smoothing.
        return self.camera_rig.update(dt)

    # ========================================================
    # RESET CAMERA
    # ========================================================

    def reset_camera(self):

        self.camera_rig.reset()

        self.current_preset = None


# ============================================================
# SELF TEST
# ============================================================

def self_test():

    registry = EngineRegistry()

    engines = registry.available_engines()

    assert len(engines) == 5

    assert "zoom_push" in engines
    assert "vertical_dive" in engines
    assert "fpv_drone" in engines
    assert "orbit_360" in engines
    assert "roll_spiral" in engines

    presets = registry.available_presets()

    assert len(presets) > 0

    return {
        "status": "success",
        "registered_engines": len(engines),
        "registered_presets": len(presets),
        "camera_rig_connected": True,
    }


if __name__ == "__main__":

    registry = EngineRegistry()

    print("CINEMATIC ENGINE INTEGRATION X")
    print("=" * 45)

    print("\nRegistered engines:")

    for name in registry.available_engines():
        print(" -", name)

    print("\nRegistered presets:")

    for name in registry.available_presets():
        print(" -", name)

    print("\nIntegration self-test:")

    print(self_test())
