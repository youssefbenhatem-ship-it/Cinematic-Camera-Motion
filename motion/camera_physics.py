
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
# VECTOR 3D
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

    def __truediv__(self, scalar):
        if abs(scalar) < 1e-12:
            raise ZeroDivisionError("Vector division by zero.")

        return Vector3(
            self.x / scalar,
            self.y / scalar,
            self.z / scalar,
        )

    def length(self):
        return math.sqrt(
            self.x ** 2 +
            self.y ** 2 +
            self.z ** 2
        )

    def normalized(self):
        magnitude = self.length()

        if magnitude < 1e-9:
            return Vector3()

        return self / magnitude

    def copy(self):
        return Vector3(
            self.x,
            self.y,
            self.z,
        )

    def is_finite(self):
        return all(
            math.isfinite(value)
            for value in (self.x, self.y, self.z)
        )


# ============================================================
# PHYSICS STATE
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

    def __init__(self, config=None, initial_position=None):

        self.config = config or PhysicsConfig()

        initial_position = initial_position or Vector3()

        self.position = initial_position.copy()
        self.velocity = Vector3()

    def step(self, target, dt):

        if not isinstance(target, Vector3):
            raise TypeError("target must be Vector3.")

        if dt <= 0 or dt > 0.1:
            raise ValueError("dt must be between 0 and 0.1.")

        cfg = self.config

        mass = max(cfg.mass, 1e-6)

        displacement = target - self.position

        spring_force = displacement * cfg.stiffness

        damping_force = self.velocity * (-cfg.damping)

        acceleration = (
            spring_force + damping_force
        ) / mass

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
            position=self.position.copy(),
            velocity=self.velocity.copy(),
            acceleration=acceleration,
        )

    def reset(self, position=None):

        position = position or Vector3()

        self.position = position.copy()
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

        if not isinstance(force, Vector3):
            raise TypeError("force must be Vector3.")

        self.velocity = self.velocity + force

    def step(self, dt):

        if dt <= 0 or dt > 0.1:
            raise ValueError("Invalid timestep.")

        displacement = self.velocity * dt

        decay = self.friction ** (dt * 60.0)

        self.velocity = self.velocity * decay

        return displacement

    def reset(self):
        self.velocity = Vector3()


# ============================================================
# CAMERA SHAKE ENGINE
# ============================================================

class CameraShakeEngine:

    def __init__(self, config=None):

        self.config = config or PhysicsConfig()

        self.time = 0.0
        self.amplitude = 0.0

    def trigger(self, strength=1.0):

        strength = abs(float(strength))

        self.amplitude = max(
            self.amplitude,
            strength * self.config.impact_strength,
        )

        self.time = 0.0

    def step(self, dt):

        if dt <= 0 or dt > 0.1:
            raise ValueError("Invalid timestep.")

        self.time += dt

        cfg = self.config

        envelope = self.amplitude * math.exp(
            -cfg.shake_decay * self.time
        )

        frequency = cfg.shake_frequency

        x = envelope * math.sin(
            self.time * frequency * 1.7
        )

        y = envelope * math.cos(
            self.time * frequency * 2.1
        )

        z = envelope * math.sin(
            self.time * frequency * 0.8
        )

        if envelope < 1e-5:
            self.amplitude = 0.0

        return Vector3(x, y, z)

    def reset(self):

        self.time = 0.0
        self.amplitude = 0.0


# ============================================================
# IMPACT REACTION ENGINE
# ============================================================

class ImpactReactionEngine:

    def __init__(self, config=None):

        self.config = config or PhysicsConfig()

        self.reaction = 0.0
        self.velocity = 0.0

    def trigger(self, strength=1.0):

        self.velocity += (
            abs(float(strength))
            * self.config.impact_strength
        )

    def step(self, dt):

        if dt <= 0 or dt > 0.1:
            raise ValueError("Invalid timestep.")

        cfg = self.config

        mass = max(cfg.mass, 1e-6)

        acceleration = (
            -cfg.stiffness * self.reaction
            -cfg.damping * self.velocity
        ) / mass

        self.velocity += acceleration * dt

        self.reaction += self.velocity * dt

        if abs(self.reaction) < 1e-6 and abs(self.velocity) < 1e-6:
            self.reaction = 0.0
            self.velocity = 0.0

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

        self.shake = CameraShakeEngine(
            self.config
        )

        self.impact = ImpactReactionEngine(
            self.config
        )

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

        impact_value = self.impact.step(dt)

        return {
            "inertia": inertia_offset,
            "shake": shake_offset,
            "impact": impact_value,
        }

    def reset(self, position=None):

        self.spring.reset(position)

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

    target = Vector3(5.0, 3.0, 10.0)

    results = []

    for _ in range(120):

        controller.move_to(
            target,
            1.0 / 60.0,
        )

        result = controller.update(
            1.0 / 60.0
        )

        results.append(result)

    assert len(results) == 120

    for result in results:

        assert result["inertia"].is_finite()
        assert result["shake"].is_finite()

        assert math.isfinite(result["impact"])

    assert controller.spring.position.is_finite()

    controller.reset(Vector3(1.0, 2.0, 3.0))

    assert controller.spring.position == Vector3(
        1.0, 2.0, 3.0
    )

    return {
        "status": "success",
        "engine": "CameraPhysicsEngineX",
        "frames_tested": 120,
        "spring": True,
        "inertia": True,
        "shake": True,
        "impact": True,
        "reset": True,
    }


if __name__ == "__main__":
    print(self_test())
