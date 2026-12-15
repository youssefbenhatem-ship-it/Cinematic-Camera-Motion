
"""
FPV & Drone Camera Engine
Cinematic Camera Transition Engine X

Procedural camera paths for FPV, drone and aerial transitions.
Returns per-frame transforms for a video renderer.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable, Dict


@dataclass(frozen=True)
class FPVConfig:
    duration: float = 1.2
    intensity: float = 1.0
    speed: float = 1.0
    easing: str = "smooth"
    zoom_strength: float = 0.35
    rotation_strength: float = 1.0
    direction: float = 1.0


@dataclass(frozen=True)
class FPVFrame:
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
    bank: float = 0.0


def clamp(v, lo=0.0, hi=1.0):
    return max(lo, min(hi, v))


def easing(t, mode="smooth"):
    t = clamp(t)

    if mode == "linear":
        return t
    if mode == "smooth":
        return t * t * (3 - 2 * t)
    if mode == "smoother":
        return t**3 * (t * (6 * t - 15) + 10)
    if mode == "in":
        return t**3
    if mode == "out":
        return 1 - (1 - t)**3
    if mode == "in_out":
        return 4*t**3 if t < 0.5 else 1 - ((-2*t + 2)**3)/2

    raise ValueError(f"Unsupported easing: {mode}")


def peak(t, power=1.0):
    return max(0.0, sin(pi * clamp(t))) ** power


def make_frame(t, config, *,
               x=0, y=0, z=0, zoom=0,
               yaw=0, pitch=0, roll=0,
               blur=0, shake=0, bank=0):

    p = easing(t, config.easing)
    k = config.intensity
    s = config.speed
    d = config.direction

    return FPVFrame(
        time=t * config.duration,
        progress=p,
        x=x * k * s,
        y=y * k * s * d,
        z=z * k * s,
        zoom=1.0 + zoom * k * config.zoom_strength,
        yaw=yaw * k * config.rotation_strength,
        pitch=pitch * k * config.rotation_strength,
        roll=roll * k * config.rotation_strength,
        blur=max(0.0, blur * k * s),
        shake=max(0.0, shake * k),
        bank=bank * k * config.rotation_strength,
    )


# 01 — Fast downward FPV dive.
def fpv_dive_bomb(t, c):
    p = easing(t, "in")
    return make_frame(
        t, c, y=2.0*p, z=1.5*p,
        zoom=1.4*p, pitch=38*p,
        blur=1.2*peak(t, 0.5),
        shake=0.12*peak(t)
    )


# 02 — High-speed forward flight.
def high_speed_flythrough(t, c):
    p = easing(t, "in_out")
    return make_frame(
        t, c, z=2.5*p, zoom=1.0*p,
        pitch=-4*p, blur=1.4*peak(t, 0.45),
        shake=0.06*peak(t)
    )


# 03 — Aggressive banking turn to the right.
def fpv_bank_right(t, c):
    p = easing(t, "smooth")
    arc = sin(pi*p)
    return make_frame(
        t, c, x=0.8*p, z=0.8*p,
        yaw=65*p, roll=-48*arc,
        bank=-55*arc, blur=0.7*peak(t)
    )


# 04 — Aggressive banking turn to the left.
def fpv_bank_left(t, c):
    p = easing(t, "smooth")
    arc = sin(pi*p)
    return make_frame(
        t, c, x=-0.8*p, z=0.8*p,
        yaw=-65*p, roll=48*arc,
        bank=55*arc, blur=0.7*peak(t)
    )


# 05 — Circular drone orbit.
def drone_orbit_reveal(t, c):
    p = easing(t, "smooth")
    angle = 2*pi*p
    return make_frame(
        t, c,
        x=1.2*(1-cos(angle)),
        y=-0.25*sin(angle),
        z=1.2*sin(angle),
        yaw=360*p,
        zoom=0.35*p,
        blur=0.45*peak(t)
    )


# 06 — Low altitude pass over the ground.
def low_altitude_flyover(t, c):
    p = easing(t, "in_out")
    return make_frame(
        t, c, y=0.65*sin(pi*p),
        z=2.4*p, pitch=9*sin(pi*p),
        blur=0.9*peak(t, 0.5),
        shake=0.08*peak(t)
    )


# 07 — Rapid vertical climb.
def drone_power_climb(t, c):
    p = easing(t, "in")
    return make_frame(
        t, c, y=-2.0*p, z=0.45*p,
        zoom=-0.25*p, pitch=-20*p,
        blur=0.9*peak(t)
    )


# 08 — Reverse pullback aerial reveal.
def aerial_pullback(t, c):
    p = easing(t, "out")
    return make_frame(
        t, c, z=-2.2*p, y=-0.4*p,
        zoom=-0.55*p, pitch=-8*p,
        blur=0.5*peak(t)
    )


# 09 — Fast sideways FPV slide.
def fpv_side_slide(t, c):
    p = easing(t, "in_out")
    return make_frame(
        t, c, x=1.8*p, z=0.55*p,
        yaw=18*p, roll=-14*sin(pi*p),
        bank=-18*sin(pi*p),
        blur=0.85*peak(t)
    )


# 10 — Drone corkscrew flight.
def drone_corkscrew(t, c):
    p = easing(t, "in_out")
    angle = 2*pi*p
    radius = 0.55*p
    return make_frame(
        t, c,
        x=radius*cos(angle),
        y=-1.1*p,
        z=radius*sin(angle)+0.7*p,
        yaw=360*p,
        roll=180*p,
        pitch=-15*p,
        blur=0.8*peak(t)
    )


# 11 — Dive, pull up and recover.
def dive_pullup(t, c):
    p = easing(t, "in_out")
    dive = 1.6*p
    recovery = 1.0*sin(pi*p)
    return make_frame(
        t, c,
        y=dive-recovery,
        z=1.8*p,
        pitch=35*sin(pi*p),
        zoom=0.8*p,
        blur=1.0*peak(t)
    )


# 12 — Fast FPV yaw whip.
def fpv_yaw_whip(t, c):
    p = easing(t, "smooth")
    whip = sin(pi*p)
    return make_frame(
        t, c, z=1.0*p,
        yaw=150*p,
        roll=22*whip,
        blur=1.5*peak(t, 0.35),
        shake=0.1*whip
    )


# 13 — Drone passes through a narrow gap.
def precision_gap_pass(t, c):
    p = easing(t, "in_out")
    squeeze = sin(pi*p)
    return make_frame(
        t, c,
        x=0.12*sin(4*pi*p),
        y=0.15*squeeze,
        z=2.0*p,
        zoom=0.65*p,
        roll=5*sin(4*pi*p),
        blur=0.9*peak(t)
    )


# 14 — Fast ascending spiral.
def ascending_spiral(t, c):
    p = easing(t, "out")
    angle = 2*pi*p
    radius = 0.7*p
    return make_frame(
        t, c,
        x=radius*cos(angle),
        y=-1.7*p,
        z=radius*sin(angle),
        yaw=360*p,
        roll=120*p,
        zoom=-0.2*p,
        blur=0.75*peak(t)
    )


# 15 — FPV impact stop.
def fpv_impact_stop(t, c):
    p = easing(t, "in")
    impact = exp(-((t-0.82)/0.07)**2)
    return make_frame(
        t, c,
        z=2.5*p,
        zoom=1.2*p,
        pitch=-8*p,
        blur=1.4*peak(t, 0.5),
        shake=0.45*impact
    )


TRANSITIONS: Dict[str, Callable] = {
    "fpv_dive_bomb": fpv_dive_bomb,
    "high_speed_flythrough": high_speed_flythrough,
    "fpv_bank_right": fpv_bank_right,
    "fpv_bank_left": fpv_bank_left,
    "drone_orbit_reveal": drone_orbit_reveal,
    "low_altitude_flyover": low_altitude_flyover,
    "drone_power_climb": drone_power_climb,
    "aerial_pullback": aerial_pullback,
    "fpv_side_slide": fpv_side_slide,
    "drone_corkscrew": drone_corkscrew,
    "dive_pullup": dive_pullup,
    "fpv_yaw_whip": fpv_yaw_whip,
    "precision_gap_pass": precision_gap_pass,
    "ascending_spiral": ascending_spiral,
    "fpv_impact_stop": fpv_impact_stop,
}


class FPVDroneEngine:

    def __init__(self, config=None):
        self.config = config or FPVConfig()

        if self.config.duration <= 0:
            raise ValueError("duration must be positive")
        if self.config.intensity < 0 or self.config.speed < 0:
            raise ValueError("intensity and speed cannot be negative")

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


def self_test():
    engine = FPVDroneEngine(
        FPVConfig(duration=1.5, intensity=1.0)
    )

    assert len(engine.names()) == 15

    for name in engine.names():
        start = engine.sample(name, 0.0)
        middle = engine.sample(name, 0.5)
        end = engine.sample(name, 1.0)

        assert start.progress == 0.0
        assert end.progress == 1.0
        assert middle.time >= 0.0

    path = engine.render_path("drone_orbit_reveal", fps=30)
    assert len(path) >= 2

    return {
        "status": "passed",
        "transitions": len(engine.names()),
        "frames": len(path)
    }


if __name__ == "__main__":
    print(self_test())
