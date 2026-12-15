
from __future__ import annotations

from dataclasses import dataclass
import math


# ============================================================
# CONFIGURATION
# ============================================================

@dataclass
class PhysicsConfig:
    mass: float = 1.0
    stiffness: float = 120.0
    damping: float = 18.0
    friction: float = 0.92
    max_velocity: float = 20.0
    shake_frequency: float = 24.0
    shake_decay: float = 5.0
    impact_strength: float = 1.0


# ============================================================
# VECTOR
# ============================================================

@dataclass
class Vector3:
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    def __add__(self, other):
        return Vector3(
            self.x + other.x,
            self.y + other.y,
            self.z + other.z,
        )

    def __sub__(self, other):
        return Vector3(
            self.x - other.x,
            self.y - other.y,
            self.z - other.z,
        )

    def __mul__(self, scalar):
        return Vector3(
            self.x * scalar,
            self.y * scalar,
            self.z * scalar,
        )

    __rmul__ = __mul__

    def length(self):
        return math.sqrt(
            self.x ** 2 +
            self.y ** 2 +
            self.z ** 2
        )

    def normalized(self):
        length = self.length()

        if length < 1e-9:
            return Vector3()

        return self * (1.0 / length)


# ============================================================
# CAMERA PHYSICS STATE
# ============================================================

@dataclass
class PhysicsState:
    position: Vector3
    velocity: Vector3
    acceleration: Vector3


# ============================================================
# SPRING DYNAMICS
# ============================================================

class SpringDynamics:

    def __init__(
        self,
        config=None,
        initial_position=None,
    ):
        self.config = config or PhysicsConfig()

        position = initial_position or Vector3()

        self.position = Vector3(
            position.x,
            position.y,
            position.z,
        )

        self.velocity = Vector3()

    def step(self, target, dt):
        if dt <= 0 or dt > 0.1:
            raise ValueError(
                "dt must be between 0 and 0.1 seconds."
            )

        cfg = self.config
        mass = max(cfg.mass, 1e-6)

        displacement = target - self.position

        spring_force = displacement * cfg.stiffness
        damping_force = self.velocity * (-cfg.damping)

        acceleration = (
            spring_force + damping_force
        ) * (1.0 / mass)

        self.velocity = (
            self.velocity + acceleration * dt
        )

        speed = self.velocity.length()

        if speed > cfg.max_velocity:
            self.velocity = (
                self.velocity.normalized()
                * cfg.max_velocity
            )

        self.position = (
            self.position + self.velocity * dt
        )

        return PhysicsState(
            position=self.position,
            velocity=self.velocity,
            acceleration=acceleration,
        )

    def reset(self, position=None):
        self.position = position or Vector3()
        self.velocity = Vector3()


# ============================================================
# INERTIA ENGINE
# ============================================================

class InertiaEngine:

    def __init__(self, friction=0.92):
        if not 0 < friction <= 1:
            raise ValueError(
                "Friction must be between 0 and 1."
            )

        self.friction = friction
        self.velocity = Vector3()

    def impulse(self, force):
        self.velocity = self.velocity + force

    def step(self, dt):
        if dt <= 0 or dt > 0.1:
            raise ValueError("Invalid timestep.")

        displacement = self.velocity * dt

        self.velocity = self.velocity * (
            self.friction ** (dt * 60.0)
        )

        return displacement

    def reset(self):
        self.velocity = Vector3()


# ============================================================
# CAMERA SHAKE
# ============================================================

class CameraShakeEngine:

    def __init__(self, config=None):
        self.config = config or PhysicsConfig()
        self.time = 0.0
        self.amplitude = 0.0

    def trigger(self, strength=1.0):
        self.amplitude = max(
            self.amplitude,
            abs(strength) * self.config.impact_strength,
        )

    def step(self, dt):
        if dt <= 0:
            raise ValueError("dt must be positive.")

        self.time += dt

        cfg = self.config

        envelope = self.amplitude * math.exp(
            -cfg.shake_decay * self.time
        )

        frequency = cfg.shake_frequency

        x = envelope * (
            math.sin(self.time * frequency * 1.7)
        )

        y = envelope * (
            math.cos(self.time * frequency * 2.1)
        )

        z = envelope * (
            math.sin(self.time * frequency * 0.8)
        )

        self.amplitude *= math.exp(
            -cfg.shake_decay * dt
        )

        return Vector3(x, y, z)

    def reset(self):
        self.time = 0.0
        self.amplitude = 0.0


# ============================================================
# IMPACT REACTION
# ============================================================

class ImpactReactionEngine:

    def __init__(self, config=None):
        self.config = config or PhysicsConfig()
        self.reaction = 0.0
        self.velocity = 0.0

    def trigger(self, strength=1.0):
        self.velocity += (
            abs(strength) *
            self.config.impact_strength
        )

    def step(self, dt):
        if dt <= 0 or dt > 0.1:
            raise ValueError("Invalid timestep.")

        cfg = self.config

        acceleration = (
            -cfg.stiffness * self.reaction
            -cfg.damping * self.velocity
        ) / max(cfg.mass, 1e-6)

        self.velocity += acceleration * dt
        self.reaction += self.velocity * dt

        return self.reaction

    def reset(self):
        self.reaction = 0.0
        self.velocity = 0.0


# ============================================================
# CAMERA PHYSICS CONTROLLER
# ============================================================

class CameraPhysicsController:

    def __init__(self, config=None):
        self.config = config or PhysicsConfig()

        self.spring = SpringDynamics(self.config)
        self.inertia = InertiaEngine(
            self.config.friction
        )
        self.shake = CameraShakeEngine(self.config)
        self.impact = ImpactReactionEngine(self.config)

    def move_to(self, target, dt):
        return self.spring.step(target, dt)

    def add_momentum(self, force):
        self.inertia.impulse(force)

    def add_impact(self, strength=1.0):
        self.impact.trigger(strength)
        self.shake.trigger(strength)

    def update(self, dt):
        inertia_offset = self.inertia.step(dt)
        shake_offset = self.shake.step(dt)
        impact_offset = self.impact.step(dt)

        return {
            "inertia": inertia_offset,
            "shake": shake_offset,
            "impact": impact_offset,
        }

    def reset(self):
        self.spring.reset()
        self.inertia.reset()
        self.shake.reset()
        self.impact.reset()


# ============================================================
# SELF TEST
# ============================================================

def self_test():

    controller = CameraPhysicsController()

    controller.add_momentum(
        Vector3(2.0, 1.0, 0.0)
    )

    controller.add_impact(1.0)

    results = []

    for _ in range(60):
        results.append(
            controller.update(1.0 / 60.0)
        )

    assert len(results) == 60

    assert all(
        math.isfinite(value)
        for result in results
        for vector in (
            result["inertia"],
            result["shake"],
        )
        for value in (vector.x, vector.y, vector.z)
    )

    return {
        "status": "success",
        "physics_system": "CameraPhysicsEngineX",
        "frames_tested": len(results),
    }


if __name__ == "__main__":
    print(self_test())
