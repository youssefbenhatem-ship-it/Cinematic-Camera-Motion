
"""
ROLL & SPIRAL ENGINE X
Cinematic Camera Transition Engine

12 procedural camera roll and spiral transitions.
Produces per-frame transforms for a renderer.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable, Dict


@dataclass(frozen=True)
class RollConfig:
    duration: float = 1.2
    intensity: float = 1.0
    speed: float = 1.0
    easing: str = "smooth"
    zoom_strength: float = 0.35
    rotation_strength: float = 1.0
    radius: float = 0.8


@dataclass(frozen=True)
class RollFrame:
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


def clamp(v, low=0.0, high=1.0):
    return max(low, min(high, v))


def ease(t, mode="smooth"):
    t = clamp(t)

    if mode == "linear":
        return t
    if mode == "smooth":
        return t*t*(3-2*t)
    if mode == "smoother":
        return t**3*(t*(6*t-15)+10)
    if mode == "in":
        return t**3
    if mode == "out":
        return 1-(1-t)**3
    if mode == "in_out":
        return 4*t**3 if t < 0.5 else 1-((-2*t+2)**3)/2

    raise ValueError(f"Unknown easing: {mode}")


def peak(t, power=1.0):
    return max(0.0, sin(pi*clamp(t)))**power


def gaussian(t, center=0.8, width=0.07):
    return exp(-((t-center)/width)**2)


def make_frame(t, c, *,
               x=0, y=0, z=0, zoom=0,
               yaw=0, pitch=0, roll=0,
               blur=0, shake=0, orbit_angle=0):

    p = ease(t, c.easing)
    k = c.intensity
    r = c.rotation_strength

    return RollFrame(
        time=t*c.duration,
        progress=p,
        x=x*k*c.radius,
        y=y*k*c.radius,
        z=z*k,
        zoom=1+zoom*k*c.zoom_strength,
        yaw=yaw*k*r,
        pitch=pitch*k*r,
        roll=roll*k*r,
        blur=max(0, blur*k*c.speed),
        shake=max(0, shake*k),
        orbit_angle=orbit_angle,
    )


# 01 — Complete cinematic barrel roll.
def barrel_roll(t, c):
    p = ease(t, "smooth")
    return make_frame(
        t, c,
        z=0.45*p,
        zoom=0.25*p,
        roll=360*p,
        blur=0.7*peak(t),
    )


# 02 — Double barrel roll.
def double_barrel_roll(t, c):
    p = ease(t, "in_out")
    return make_frame(
        t, c,
        z=0.8*p,
        zoom=0.55*p,
        roll=720*p,
        yaw=30*p,
        blur=1.3*peak(t, 0.4),
        shake=0.08*peak(t),
    )


# 03 — Fast corkscrew movement.
def corkscrew(t, c):
    p = ease(t, "in_out")
    angle = 4*pi*p
    radius = 0.7*p

    return make_frame(
        t, c,
        x=radius*cos(angle),
        y=radius*sin(angle),
        z=1.2*p,
        roll=720*p,
        yaw=180*p,
        zoom=0.8*p,
        blur=0.9*peak(t),
        orbit_angle=angle,
    )


# 04 — Spiral whip transition.
def spiral_whip(t, c):
    p = ease(t, "in_out")
    angle = 3*pi*p
    whip = peak(t, 0.35)

    return make_frame(
        t, c,
        x=0.6*cos(angle)*p,
        y=0.6*sin(angle)*p,
        z=1.4*p,
        roll=540*p,
        yaw=220*p,
        zoom=0.75*p,
        blur=1.5*whip,
        shake=0.12*whip,
        orbit_angle=angle,
    )


# 05 — Slow controlled roll reveal.
def slow_roll_reveal(t, c):
    p = ease(t, "smoother")
    return make_frame(
        t, c,
        z=0.35*p,
        zoom=0.2*p,
        roll=180*p,
        pitch=-8*p,
        blur=0.15*peak(t),
    )


# 06 — Inverted camera flip.
def inverted_flip(t, c):
    p = ease(t, "smooth")
    return make_frame(
        t, c,
        y=0.4*sin(pi*p),
        z=0.8*p,
        roll=180*p,
        pitch=25*sin(pi*p),
        zoom=0.4*p,
        blur=0.65*peak(t),
    )


# 07 — Vertical spiral dive.
def vertical_spiral_dive(t, c):
    p = ease(t, "in")
    angle = 3*pi*p
    radius = 0.5*p

    return make_frame(
        t, c,
        x=radius*cos(angle),
        y=1.8*p,
        z=0.9*p,
        roll=540*p,
        yaw=180*p,
        pitch=30*p,
        zoom=0.9*p,
        blur=1.0*peak(t),
        orbit_angle=angle,
    )


# 08 — Reverse spiral rise.
def reverse_spiral_rise(t, c):
    p = ease(t, "out")
    angle = -3*pi*p
    radius = 0.55*p

    return make_frame(
        t, c,
        x=radius*cos(angle),
        y=-1.5*p,
        z=-0.5*p,
        roll=-540*p,
        yaw=-160*p,
        pitch=-20*p,
        zoom=-0.3*p,
        blur=0.8*peak(t),
        orbit_angle=angle,
    )


# 09 — Roll and punch zoom.
def roll_punch(t, c):
    p = ease(t, "in_out")
    hit = peak(t, 0.4)

    return make_frame(
        t, c,
        z=1.2*p,
        zoom=1.4*p,
        roll=270*p,
        yaw=35*p,
        blur=1.4*hit,
        shake=0.18*hit,
    )


# 10 — Asymmetric diagonal spiral.
def diagonal_spiral(t, c):
    p = ease(t, "smooth")
    angle = 2*pi*p

    return make_frame(
        t, c,
        x=0.8*cos(angle)*p,
        y=0.45*sin(angle)*p,
        z=1.0*p,
        roll=360*p,
        yaw=120*p,
        pitch=20*p,
        zoom=0.55*p,
        blur=0.75*peak(t),
        orbit_angle=angle,
    )


# 11 — High velocity death roll style.
def high_velocity_roll(t, c):
    p = ease(t, "in")
    hit = peak(t, 0.3)

    return make_frame(
        t, c,
        z=2.0*p,
        zoom=1.1*p,
        roll=540*p,
        yaw=80*p,
        pitch=25*p,
        blur=1.8*hit,
        shake=0.2*hit,
    )


# 12 — Hybrid orbit and barrel roll.
def hybrid_orbit_barrel(t, c):
    p = ease(t, "in_out")
    angle = 2*pi*p

    return make_frame(
        t, c,
        x=0.85*cos(angle),
        y=0.3*sin(angle),
        z=1.1*p,
        zoom=0.7*p,
        yaw=360*p,
        roll=360*p,
        pitch=18*p,
        blur=0.9*peak(t),
        orbit_angle=angle,
    )


TRANSITIONS: Dict[str, Callable] = {
    "barrel_roll": barrel_roll,
    "double_barrel_roll": double_barrel_roll,
    "corkscrew": corkscrew,
    "spiral_whip": spiral_whip,
    "slow_roll_reveal": slow_roll_reveal,
    "inverted_flip": inverted_flip,
    "vertical_spiral_dive": vertical_spiral_dive,
    "reverse_spiral_rise": reverse_spiral_rise,
    "roll_punch": roll_punch,
    "diagonal_spiral": diagonal_spiral,
    "high_velocity_roll": high_velocity_roll,
    "hybrid_orbit_barrel": hybrid_orbit_barrel,
}


class RollSpiralEngine:

    def __init__(self, config=None):
        self.config = config or RollConfig()

        if self.config.duration <= 0:
            raise ValueError("duration must be positive")
        if self.config.intensity < 0:
            raise ValueError("intensity cannot be negative")
        if self.config.speed < 0:
            raise ValueError("speed cannot be negative")

    def sample(self, name, t):
        if name not in TRANSITIONS:
            raise KeyError(f"Unknown transition: {name}")

        if not 0 <= t <= 1:
            raise ValueError("t must be between 0 and 1")

        return TRANSITIONS[name](t, self.config)

    def render_path(self, name, fps=30):
        if fps <= 0:
            raise ValueError("fps must be positive")

        count = max(2, round(self.config.duration*fps))

        return [
            self.sample(name, i/(count-1))
            for i in range(count)
        ]

    @staticmethod
    def names():
        return list(TRANSITIONS.keys())


def self_test():
    engine = RollSpiralEngine(
        RollConfig(duration=1.2)
    )

    assert len(engine.names()) == 12

    for name in engine.names():
        start = engine.sample(name, 0)
        middle = engine.sample(name, 0.5)
        end = engine.sample(name, 1)

        assert start.progress == 0
        assert end.progress == 1
        assert middle.time >= 0

    path = engine.render_path("barrel_roll", fps=30)

    return {
        "status": "passed",
        "transition_count": len(engine.names()),
        "frame_count": len(path),
    }


if __name__ == "__main__":
    print(self_test())
