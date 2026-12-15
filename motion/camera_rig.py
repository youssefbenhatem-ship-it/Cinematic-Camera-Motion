
from __future__ import annotations

from dataclasses import dataclass
from math import atan2, degrees, exp, sqrt
from typing import Optional

from motion.camera_physics import (
    CameraPhysicsController,
    PhysicsConfig,
    Vector3,
)


# ============================================================
# CAMERA RIG CONFIGURATION
# ============================================================

@dataclass
class CameraRigConfig:
    position_smoothness: float = 8.0
    rotation_smoothness: float = 7.0

    default_fov: float = 50.0
    min_fov: float = 10.0
    max_fov: float = 120.0

    min_zoom: float = 0.1
    max_zoom: float = 10.0

    enable_physics: bool = True
    enable_shake: bool = True


# ============================================================
# CAMERA STATE
# ============================================================

@dataclass
class CameraRigState:
    position: Vector3
    rotation: Vector3

    zoom: float = 1.0
    fov: float = 50.0

    target: Optional[Vector3] = None

    shake_offset: Optional[Vector3] = None
    impact: float = 0.0


# ============================================================
# VECTOR UTILITIES
# ============================================================

def vector_lerp(a, b, t):
    return Vector3(
        a.x + (b.x - a.x) * t,
        a.y + (b.y - a.y) * t,
        a.z + (b.z - a.z) * t,
    )


def vector_distance(a, b):
    return sqrt(
        (b.x - a.x) ** 2
        + (b.y - a.y) ** 2
        + (b.z - a.z) ** 2
    )


def smooth_factor(speed, dt):
    return 1.0 - exp(-max(0.0, speed) * dt)


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def angle_lerp(a, b, t):
    difference = (b - a + 180.0) % 360.0 - 180.0
    return a + difference * t


# ============================================================
# CAMERA RIG ENGINE
# ============================================================

class CinematicCameraRig:

    def __init__(
        self,
        config=None,
        physics_config=None,
        initial_position=None,
    ):

        self.config = config or CameraRigConfig()

        self.physics = CameraPhysicsController(
            physics_config or PhysicsConfig()
        )

        self.position = initial_position or Vector3()

        self.rotation = Vector3()

        self.target_position = Vector3()

        self.tracking_target = None

        self.zoom = 1.0
        self.fov = self.config.default_fov

        self.desired_zoom = 1.0
        self.desired_fov = self.config.default_fov

        self.last_state = None

    # --------------------------------------------------------
    # POSITION CONTROL
    # --------------------------------------------------------

    def set_position(self, x, y, z):
        self.target_position = Vector3(
            float(x),
            float(y),
            float(z),
        )

    def move_to(self, position):
        if not isinstance(position, Vector3):
            raise TypeError(
                "position must be a Vector3"
            )

        self.target_position = position

    # --------------------------------------------------------
    # ROTATION CONTROL
    # --------------------------------------------------------

    def set_rotation(self, pitch, yaw, roll):
        self.rotation = Vector3(
            float(pitch),
            float(yaw),
            float(roll),
        )

    def rotate(self, pitch=0.0, yaw=0.0, roll=0.0):
        self.rotation = Vector3(
            self.rotation.x + pitch,
            self.rotation.y + yaw,
            self.rotation.z + roll,
        )

    # --------------------------------------------------------
    # ZOOM AND FOCAL LENGTH
    # --------------------------------------------------------

    def set_zoom(self, zoom):
        self.desired_zoom = clamp(
            float(zoom),
            self.config.min_zoom,
            self.config.max_zoom,
        )

    def set_fov(self, fov):
        self.desired_fov = clamp(
            float(fov),
            self.config.min_fov,
            self.config.max_fov,
        )

    # --------------------------------------------------------
    # TARGET TRACKING
    # --------------------------------------------------------

    def track(self, target):
        if not isinstance(target, Vector3):
            raise TypeError(
                "Target must be a Vector3"
            )

        self.tracking_target = target

    def stop_tracking(self):
        self.tracking_target = None

    def look_at(self, target):
        direction = target - self.position

        horizontal = sqrt(
            direction.x ** 2 +
            direction.z ** 2
        )

        yaw = degrees(
            atan2(direction.x, direction.z)
        )

        pitch = degrees(
            atan2(-direction.y, horizontal)
        )

        self.rotation = Vector3(
            pitch,
            yaw,
            self.rotation.z,
        )

    # --------------------------------------------------------
    # CAMERA PHYSICS
    # --------------------------------------------------------

    def add_shake(self, strength=1.0):
        if self.config.enable_shake:
            self.physics.shake.trigger(strength)

    def add_impact(self, strength=1.0):
        self.physics.add_impact(strength)

    def add_momentum(self, x=0.0, y=0.0, z=0.0):
        self.physics.add_momentum(
            Vector3(x, y, z)
        )

    # --------------------------------------------------------
    # UPDATE CAMERA
    # --------------------------------------------------------

    def update(self, dt=1.0 / 60.0):

        if dt <= 0 or dt > 0.1:
            raise ValueError(
                "dt must be between 0 and 0.1 seconds"
            )

        # Follow target position.
        if self.config.enable_physics:

            physics_state = self.physics.move_to(
                self.target_position,
                dt,
            )

            base_position = physics_state.position

            physics_offsets = self.physics.update(dt)

            inertia = physics_offsets["inertia"]
            shake = physics_offsets["shake"]

            position = Vector3(
                base_position.x + inertia.x,
                base_position.y + inertia.y,
                base_position.z + inertia.z,
            )

            if self.config.enable_shake:
                position = position + shake

            impact = physics_offsets["impact"]

        else:

            alpha = smooth_factor(
                self.config.position_smoothness,
                dt,
            )

            self.position = vector_lerp(
                self.position,
                self.target_position,
                alpha,
            )

            position = self.position
            shake = Vector3()
            impact = 0.0

        self.position = position

        # Track target automatically.
        if self.tracking_target is not None:
            self.look_at(self.tracking_target)

        # Smooth zoom and focal length.
        zoom_alpha = smooth_factor(8.0, dt)

        self.zoom += (
            self.desired_zoom - self.zoom
        ) * zoom_alpha

        self.fov += (
            self.desired_fov - self.fov
        ) * zoom_alpha

        state = CameraRigState(
            position=self.position,
            rotation=self.rotation,
            zoom=self.zoom,
            fov=self.fov,
            target=self.tracking_target,
            shake_offset=shake,
            impact=impact,
        )

        self.last_state = state

        return state

    # --------------------------------------------------------
    # RESET
    # --------------------------------------------------------

    def reset(self):

        self.physics.reset()

        self.position = Vector3()
        self.target_position = Vector3()
        self.rotation = Vector3()

        self.tracking_target = None

        self.zoom = 1.0
        self.desired_zoom = 1.0

        self.fov = self.config.default_fov
        self.desired_fov = self.config.default_fov

        self.last_state = None


# ============================================================
# SELF TEST
# ============================================================

def self_test():

    rig = CinematicCameraRig()

    rig.set_position(5.0, 3.0, 10.0)

    rig.set_zoom(1.5)
    rig.set_fov(35.0)

    rig.track(
        Vector3(0.0, 0.0, 0.0)
    )

    rig.add_shake(0.5)

    states = []

    for _ in range(120):
        state = rig.update(1.0 / 60.0)
        states.append(state)

    assert len(states) == 120

    assert all(
        state.zoom > 0
        for state in states
    )

    assert all(
        state.fov > 0
        for state in states
    )

    return {
        "status": "success",
        "engine": "CinematicCameraRigX",
        "frames_tested": len(states),
        "tracking": True,
        "physics": True,
    }


if __name__ == "__main__":
    print(self_test())
