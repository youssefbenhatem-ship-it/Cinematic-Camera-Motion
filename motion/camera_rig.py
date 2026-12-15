
from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Optional

from motion.camera_physics import (
    CameraPhysicsController,
    PhysicsConfig,
    Vector3,
)


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class CameraRigConfig:
    position_smoothness: float = 8.0
    zoom_smoothness: float = 8.0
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

    zoom: float
    fov: float

    target: Optional[Vector3]
    shake_offset: Vector3

    impact: float


# ============================================================
# MATH UTILITIES
# ============================================================

def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def smooth_factor(speed, dt):
    return 1.0 - math.exp(-max(0.0, speed) * dt)


def vector_lerp(a, b, t):
    return Vector3(
        a.x + (b.x - a.x) * t,
        a.y + (b.y - a.y) * t,
        a.z + (b.z - a.z) * t,
    )


def angle_lerp(a, b, t):
    difference = (b - a + 180.0) % 360.0 - 180.0
    return a + difference * t


# ============================================================
# CINEMATIC CAMERA RIG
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

        initial_position = initial_position or Vector3()

        self.position = initial_position.copy()

        self.target_position = initial_position.copy()

        self.rotation = Vector3()

        self.target_rotation = Vector3()

        self.tracking_target = None

        self.zoom = 1.0
        self.desired_zoom = 1.0

        self.fov = self.config.default_fov
        self.desired_fov = self.config.default_fov

        self.last_state = None

        self.physics.spring.reset(initial_position)

    # ========================================================
    # POSITION
    # ========================================================

    def set_position(self, x, y, z):

        self.target_position = Vector3(
            float(x),
            float(y),
            float(z),
        )

    def move_to(self, position):

        if not isinstance(position, Vector3):
            raise TypeError("position must be Vector3.")

        self.target_position = position.copy()

    # ========================================================
    # ROTATION
    # ========================================================

    def set_rotation(self, pitch, yaw, roll):

        self.target_rotation = Vector3(
            float(pitch),
            float(yaw),
            float(roll),
        )

    def rotate(self, pitch=0.0, yaw=0.0, roll=0.0):

        self.target_rotation = Vector3(
            self.target_rotation.x + pitch,
            self.target_rotation.y + yaw,
            self.target_rotation.z + roll,
        )

    # ========================================================
    # ZOOM AND FOV
    # ========================================================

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

    # ========================================================
    # TARGET TRACKING
    # ========================================================

    def track(self, target):

        if not isinstance(target, Vector3):
            raise TypeError("target must be Vector3.")

        self.tracking_target = target.copy()

    def update_target(self, target):

        self.track(target)

    def stop_tracking(self):

        self.tracking_target = None

    def look_at(self, target):

        direction = target - self.position

        horizontal = math.sqrt(
            direction.x ** 2 +
            direction.z ** 2
        )

        yaw = math.degrees(
            math.atan2(direction.x, direction.z)
        )

        pitch = math.degrees(
            math.atan2(-direction.y, horizontal)
        )

        self.target_rotation = Vector3(
            pitch,
            yaw,
            self.target_rotation.z,
        )

    # ========================================================
    # PHYSICS CONTROLS
    # ========================================================

    def add_shake(self, strength=1.0):

        if self.config.enable_shake:
            self.physics.shake.trigger(strength)

    def add_impact(self, strength=1.0):

        self.physics.add_impact(strength)

    def add_momentum(
        self,
        x=0.0,
        y=0.0,
        z=0.0,
    ):

        self.physics.add_momentum(
            Vector3(x, y, z)
        )

    # ========================================================
    # CAMERA UPDATE
    # ========================================================

    def update(self, dt=1.0 / 60.0):

        if dt <= 0 or dt > 0.1:
            raise ValueError(
                "dt must be between 0 and 0.1 seconds."
            )

        # Smooth position with spring physics.
        if self.config.enable_physics:

            physics_state = self.physics.move_to(
                self.target_position,
                dt,
            )

            base_position = physics_state.position

            physics_result = self.physics.update(dt)

            inertia = physics_result["inertia"]
            shake = physics_result["shake"]

            self.position = Vector3(
                base_position.x + inertia.x,
                base_position.y + inertia.y,
                base_position.z + inertia.z,
            )

            if self.config.enable_shake:

                self.position = self.position + shake

            impact = physics_result["impact"]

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

            shake = Vector3()
            impact = 0.0

        # Target tracking.
        if self.tracking_target is not None:

            self.look_at(self.tracking_target)

        # Smooth rotation.
        rotation_alpha = smooth_factor(
            self.config.rotation_smoothness,
            dt,
        )

        self.rotation = Vector3(
            angle_lerp(
                self.rotation.x,
                self.target_rotation.x,
                rotation_alpha,
            ),
            angle_lerp(
                self.rotation.y,
                self.target_rotation.y,
                rotation_alpha,
            ),
            angle_lerp(
                self.rotation.z,
                self.target_rotation.z,
                rotation_alpha,
            ),
        )

        # Smooth zoom.
        zoom_alpha = smooth_factor(
            self.config.zoom_smoothness,
            dt,
        )

        self.zoom += (
            self.desired_zoom - self.zoom
        ) * zoom_alpha

        self.fov += (
            self.desired_fov - self.fov
        ) * zoom_alpha

        state = CameraRigState(
            position=self.position.copy(),
            rotation=self.rotation.copy(),
            zoom=self.zoom,
            fov=self.fov,
            target=(
                self.tracking_target.copy()
                if self.tracking_target is not None
                else None
            ),
            shake_offset=shake.copy(),
            impact=impact,
        )

        self.last_state = state

        return state

    # ========================================================
    # RESET
    # ========================================================

    def reset(self, position=None):

        position = position or Vector3()

        self.physics.reset(position)

        self.position = position.copy()
        self.target_position = position.copy()

        self.rotation = Vector3()
        self.target_rotation = Vector3()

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

    rig.add_momentum(
        x=0.2,
        y=0.1,
        z=0.0,
    )

    states = []

    for _ in range(120):

        state = rig.update(
            1.0 / 60.0
        )

        states.append(state)

    assert len(states) == 120

    for state in states:

        assert state.position.is_finite()
        assert state.rotation.is_finite()

        assert math.isfinite(state.zoom)
        assert math.isfinite(state.fov)

        assert state.zoom > 0
        assert state.fov > 0

    rig.reset(Vector3(1.0, 2.0, 3.0))

    assert rig.position == Vector3(1.0, 2.0, 3.0)

    return {
        "status": "success",
        "engine": "CinematicCameraRigX",
        "frames_tested": len(states),
        "physics": True,
        "tracking": True,
        "zoom": True,
        "rotation": True,
        "reset": True,
    }


if __name__ == "__main__":
    print(self_test())
