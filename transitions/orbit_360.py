
"""
ORBIT & 360 CAMERA ENGINE X
Cinematic Camera Transition Engine

15 procedural orbit and 360-degree camera transitions.
Generates per-frame camera transform data for a renderer.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable, Dict


# ============================================================
# DATA MODELS
# ============================================================

@dataclass(frozen=True)
class OrbitConfig:
    duration: float = 1.5
    intensity: float = 1.0
    speed: float = 1.0
    easing: str = "smooth"
    zoom_strength: float = 0.35
    rotation_strength: float = 1.0
    orbit_radius: float = 1.0
    direction: float = 1.0


@dataclass(frozen=True)
class OrbitFrame:
    time: float
    progress: float
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    zoom: float = 1.0
    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    blur: float = 0.0
    shake: float = 0.0
    orbit_angle: float = 0.0
    focus_x: float = 0.0
    focus_y: float = 0.0


# ============================================================
# MATHEMATICAL UTILITIES
# ============================================================

def clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


def ease(t, mode="smooth"):
    t = clamp(t)

    if mode == "linear":
        return t
    if mode == "smooth":
        return t * t * (3 - 2 * t)
    if mode == "smoother":
        return t**3 * (t * (6*t - 15) + 10)
    if mode == "in":
        return t**3
    if mode == "out":
        return 1 - (1-t)**3
    if mode == "in_out":
        return (
            4*t**3 if t < 0.5
            else 1 - ((-2*t+2)**3)/2
        )

    raise ValueError(f"Unknown easing: {mode}")


def peak(t, power=1.0):
    return max(0.0, sin(pi * clamp(t))) ** power


def impact(t, center=0.8, width=0.08):
    return exp(-((t-center)/width)**2)


def circular_position(angle, radius):
    return (
        radius * cos(angle),
        radius * sin(angle)
    )


# ============================================================
# FRAME FACTORY
# ============================================================

def make_frame(
    t,
    config,
    *,
    x=0.0,
    y=0.0,
    z=0.0,
    zoom=0.0,
    yaw=0.0,
    pitch=0.0,
    roll=0.0,
    blur=0.0,
    shake=0.0,
    orbit_angle=0.0,
    focus_x=0.0,
    focus_y=0.0,
):
    p = ease(t, config.easing)
    k = config.intensity
    radius = config.orbit_radius
    direction = config.direction

    return OrbitFrame(
        time=t * config.duration,
        progress=p,
        x=x * k * radius,
        y=y * k * radius,
        z=z * k,
        zoom=1.0 + zoom * k * config.zoom_strength,
        yaw=yaw * k * config.rotation_strength * direction,
        pitch=pitch * k * config.rotation_strength,
        roll=roll * k * config.rotation_strength,
        blur=max(0.0, blur * k),
        shake=max(0.0, shake * k),
        orbit_angle=orbit_angle * direction,
        focus_x=focus_x * k,
        focus_y=focus_y * k,
    )


# ============================================================
# 01 — FULL 360 ORBIT REVEAL
# ============================================================

def orbit_360_reveal(t, c):
    p = ease(t, "smooth")
    angle = 2*pi*p
    x, z = circular_position(angle, 1.0)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=360*p,
        zoom=0.25*p,
        orbit_angle=angle,
        blur=0.5*peak(t),
        focus_x=-0.3*x,
    )


# ============================================================
# 02 — INFINITE ORBIT
# ============================================================

def infinite_orbit(t, c):
    p = ease(t, "linear")
    angle = 2*pi*p
    x, z = circular_position(angle, 1.2)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=360*p,
        orbit_angle=angle,
        focus_x=-0.35*x,
        focus_y=-0.15*sin(angle),
    )


# ============================================================
# 03 — REVERSE ORBIT
# ============================================================

def reverse_orbit(t, c):
    p = ease(t, "smooth")
    angle = -2*pi*p
    x, z = circular_position(angle, 1.0)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=-360*p,
        zoom=-0.2*p,
        orbit_angle=angle,
        blur=0.4*peak(t),
    )


# ============================================================
# 04 — WHIP ORBIT
# ============================================================

def whip_orbit(t, c):
    p = ease(t, "in_out")
    angle = 2*pi*p
    whip = peak(t, 0.35)
    x, z = circular_position(angle, 1.0)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=360*p,
        roll=35*whip,
        zoom=0.45*p,
        orbit_angle=angle,
        blur=1.5*whip,
        shake=0.12*whip,
    )


# ============================================================
# 05 — BULLET TIME ORBIT
# ============================================================

def bullet_time_orbit(t, c):
    # Slow center movement with faster entry and exit.
    p = ease(t, "smooth")
    angle = 270*p
    x, z = circular_position(angle*pi/180, 1.15)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=angle,
        roll=8*sin(pi*p),
        orbit_angle=angle*pi/180,
        zoom=0.18*p,
        blur=0.18*peak(t),
    )


# ============================================================
# 06 — SPIRAL ORBIT
# ============================================================

def spiral_orbit(t, c):
    p = ease(t, "in_out")
    angle = 4*pi*p
    radius = 0.25 + 0.9*p
    x, z = circular_position(angle, radius)

    return make_frame(
        t, c,
        x=x,
        y=-0.4*p,
        z=z,
        yaw=720*p,
        roll=180*p,
        zoom=0.6*p,
        orbit_angle=angle,
        blur=0.85*peak(t),
    )


# ============================================================
# 07 — HALF ORBIT
# ============================================================

def half_orbit(t, c):
    p = ease(t, "smooth")
    angle = pi*p
    x, z = circular_position(angle, 1.3)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=180*p,
        zoom=0.3*p,
        orbit_angle=angle,
        focus_x=-0.4*x,
    )


# ============================================================
# 08 — FULL CIRCLE PUSH
# ============================================================

def full_circle_push(t, c):
    p = ease(t, "in_out")
    angle = 2*pi*p
    radius = 1.5*(1-p)
    x, z = circular_position(angle, radius)

    return make_frame(
        t, c,
        x=x,
        z=z,
        zoom=1.2*p,
        yaw=360*p,
        orbit_angle=angle,
        blur=0.7*peak(t),
    )


# ============================================================
# 09 — ORBIT ZOOM
# ============================================================

def orbit_zoom(t, c):
    p = ease(t, "smooth")
    angle = 2*pi*p
    x, z = circular_position(angle, 0.85)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=360*p,
        zoom=1.4*p,
        orbit_angle=angle,
        blur=0.6*peak(t),
        focus_x=-0.25*x,
    )


# ============================================================
# 10 — LOW ANGLE ORBIT
# ============================================================

def low_angle_orbit(t, c):
    p = ease(t, "smooth")
    angle = 2*pi*p
    x, z = circular_position(angle, 1.1)

    return make_frame(
        t, c,
        x=x,
        y=0.55*sin(angle),
        z=z,
        yaw=360*p,
        pitch=-28,
        orbit_angle=angle,
        zoom=0.25*p,
    )


# ============================================================
# 11 — HIGH ANGLE ORBIT
# ============================================================

def high_angle_orbit(t, c):
    p = ease(t, "smooth")
    angle = 2*pi*p
    x, z = circular_position(angle, 1.0)

    return make_frame(
        t, c,
        x=x,
        y=-0.65,
        z=z,
        yaw=360*p,
        pitch=35,
        orbit_angle=angle,
        zoom=-0.2*p,
    )


# ============================================================
# 12 — FAST 360 SPIN
# ============================================================

def fast_360_spin(t, c):
    p = ease(t, "in_out")
    angle = 4*pi*p
    spin_peak = peak(t, 0.4)
    x, z = circular_position(angle, 0.35)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=720*p,
        roll=360*p,
        orbit_angle=angle,
        blur=1.5*spin_peak,
        shake=0.12*spin_peak,
    )


# ============================================================
# 13 — SLOW CINEMATIC ORBIT
# ============================================================

def slow_cinematic_orbit(t, c):
    p = ease(t, "smoother")
    angle = pi*p
    x, z = circular_position(angle, 1.0)

    return make_frame(
        t, c,
        x=x,
        z=z,
        yaw=180*p,
        zoom=0.15*p,
        orbit_angle=angle,
        focus_x=-0.3*x,
        focus_y=-0.1*sin(angle),
        blur=0.12*peak(t),
    )


# ============================================================
# 14 — ORBIT PULLBACK
# ============================================================

def orbit_pullback(t, c):
    p = ease(t, "out")
    angle = 2*pi*p
    radius = 0.25 + 1.5*p
    x, z = circular_position(angle, radius)

    return make_frame(
        t, c,
        x=x,
        z=z,
        zoom=-0.7*p,
        yaw=360*p,
        orbit_angle=angle,
        blur=0.5*peak(t),
    )


# ============================================================
# 15 — HYBRID ORBIT DIVE
# ============================================================

def hybrid_orbit_dive(t, c):
    p = ease(t, "in_out")
    angle = 2*pi*p
    radius = 0.4 + 0.7*p
    x, z = circular_position(angle, radius)
    dive = p*p

    return make_frame(
        t, c,
        x=x,
        y=1.6*dive,
        z=z+1.2*dive,
        zoom=0.9*p,
        yaw=360*p,
        pitch=25*p,
        roll=90*p,
        orbit_angle=angle,
        blur=1.0*peak(t),
        shake=0.08*peak(t),
    )


# ============================================================
# REGISTRY
# ============================================================

TRANSITIONS: Dict[str, Callable] = {
    "orbit_360_reveal": orbit_360_reveal,
    "infinite_orbit": infinite_orbit,
    "reverse_orbit": reverse_orbit,
    "whip_orbit": whip_orbit,
    "bullet_time_orbit": bullet_time_orbit,
    "spiral_orbit": spiral_orbit,
    "half_orbit": half_orbit,
    "full_circle_push": full_circle_push,
    "orbit_zoom": orbit_zoom,
    "low_angle_orbit": low_angle_orbit,
    "high_angle_orbit": high_angle_orbit,
    "fast_360_spin": fast_360_spin,
    "slow_cinematic_orbit": slow_cinematic_orbit,
    "orbit_pullback": orbit_pullback,
    "hybrid_orbit_dive": hybrid_orbit_dive,
}


# ============================================================
# ENGINE
# ============================================================

class Orbit360Engine:

    def __init__(self, config=None):
        self.config = config or OrbitConfig()

        if self.config.duration <= 0:
            raise ValueError("duration must be positive")

        if self.config.intensity < 0:
            raise ValueError("intensity cannot be negative")

        if self.config.orbit_radius < 0:
            raise ValueError("orbit_radius cannot be negative")

    def sample(self, name, t):
        if name not in TRANSITIONS:
            raise KeyError(f"Unknown transition: {name}")

        if not 0 <= t <= 1:
            raise ValueError("t must be between 0 and 1")

        return TRANSITIONS[name](t, self.config)

    def render_path(self, name, fps=30):
        if fps <= 0:
            raise ValueError("fps must be positive")

        count = max(2, round(self.config.duration * fps))

        return [
            self.sample(name, i/(count-1))
            for i in range(count)
        ]

    @staticmethod
    def names():
        return list(TRANSITIONS.keys())


# ============================================================
# SELF TEST
# ============================================================

def self_test():
    engine = Orbit360Engine(
        OrbitConfig(
            duration=1.5,
            intensity=1.0,
            orbit_radius=1.0,
        )
    )

    names = engine.names()

    assert len(names) == 15

    for name in names:
        start = engine.sample(name, 0.0)
        middle = engine.sample(name, 0.5)
        end = engine.sample(name, 1.0)

        assert start.progress == 0.0
        assert end.progress == 1.0
        assert middle.time >= 0.0

    path = engine.render_path("orbit_360_reveal", fps=30)

    return {
        "status": "passed",
        "transition_count": len(names),
        "frame_count": len(path),
    }


if __name__ == "__main__":
    print(self_test())
