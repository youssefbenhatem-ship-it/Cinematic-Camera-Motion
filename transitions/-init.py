
"""
Vertical Dive & Rise Engine
Cinematic Camera Transition Engine X

15 procedural vertical camera transitions.
Outputs per-frame camera transforms for a renderer.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable, Dict, Optional


@dataclass(frozen=True)
class VerticalConfig:
    duration: float = 1.0
    intensity: float = 1.0
    easing: str = "smooth"
    direction: float = 1.0
    zoom_strength: float = 0.35
    rotation_strength: float = 1.0
    perspective: float = 1.0
    seed: int = 0


@dataclass(frozen=True)
class CameraFrame:
    time: float
    progress: float
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    zoom: float = 1.0
    rotation: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0
    blur: float = 0.0
    shake: float = 0.0
    focus_y: float = 0.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def ease(t: float, mode: str) -> float:
    t = clamp(t, 0.0, 1.0)

    if mode == "linear":
        return t
    if mode == "smooth":
        return t * t * (3.0 - 2.0 * t)
    if mode == "smoother":
        return t**3 * (t * (6.0 * t - 15.0) + 10.0)
    if mode == "ease_in":
        return t * t * t
    if mode == "ease_out":
        return 1.0 - (1.0 - t) ** 3
    if mode == "ease_in_out":
        return 4.0 * t**3 if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) / 2.0
    if mode == "exponential":
        return 0.0 if t == 0.0 else 1.0 if t == 1.0 else 2 ** (10 * t - 10)
    raise ValueError(f"Unknown easing: {mode}")


def smooth_peak(t: float, power: float = 1.0) -> float:
    """Zero at both ends, maximum at the midpoint."""
    return max(0.0, sin(pi * clamp(t, 0.0, 1.0))) ** power


def _frame(
    t: float,
    config: VerticalConfig,
    *,
    y: float = 0.0,
    x: float = 0.0,
    z: float = 0.0,
    zoom: float = 0.0,
    rotation: float = 0.0,
    pitch: float = 0.0,
    roll: float = 0.0,
    blur: float = 0.0,
    shake: float = 0.0,
    focus_y: float = 0.0,
) -> CameraFrame:
    raw = clamp(t, 0.0, 1.0)
    p = ease(raw, config.easing)
    k = config.intensity
    d = config.direction

    return CameraFrame(
        time=raw * config.duration,
        progress=p,
        x=x * k,
        y=y * k * d,
        z=z * k,
        zoom=1.0 + zoom * k * config.zoom_strength,
        rotation=rotation * k * config.rotation_strength,
        pitch=pitch * k,
        roll=roll * k * config.rotation_strength,
        blur=max(0.0, blur * k),
        shake=max(0.0, shake * k),
        focus_y=focus_y * k,
    )


# 01 — Fast camera dive toward the ground.
def vertical_dive(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, c.easing)
    peak = smooth_peak(t, 0.65)
    return _frame(
        t, c,
        y=1.35 * p,
        z=0.25 * p,
        zoom=0.8 * p,
        pitch=18 * p,
        blur=0.7 * peak,
        focus_y=0.5 * p,
    )


# 02 — Camera rises vertically into a reveal.
def vertical_rise(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, c.easing)
    peak = smooth_peak(t)
    return _frame(
        t, c,
        y=-1.25 * p,
        z=-0.15 * p,
        zoom=-0.25 * p,
        pitch=-12 * p,
        blur=0.45 * peak,
        focus_y=-0.4 * p,
    )


# 03 — Dive through a foreground subject.
def dive_through(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in")
    peak = smooth_peak(t, 0.45)
    return _frame(
        t, c,
        y=1.8 * p,
        z=1.2 * p,
        zoom=1.6 * p,
        pitch=25 * p,
        blur=1.0 * peak,
        shake=0.08 * peak,
    )


# 04 — Rising camera with a wide reveal.
def rise_reveal(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_out")
    peak = smooth_peak(t)
    return _frame(
        t, c,
        y=-1.7 * p,
        z=-0.5 * p,
        zoom=-0.45 * p,
        pitch=-18 * p,
        blur=0.55 * peak,
        focus_y=-0.7 * p,
    )


# 05 — Sudden downward drop and impact.
def drop_reveal(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in")
    impact = exp(-((t - 0.82) / 0.09) ** 2)
    return _frame(
        t, c,
        y=2.0 * p,
        z=0.35 * p,
        zoom=0.9 * p,
        pitch=20 * p,
        blur=0.9 * smooth_peak(t, 0.5),
        shake=0.3 * impact,
    )


# 06 — Smooth crane-down movement.
def crane_down(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "smoother")
    return _frame(
        t, c,
        y=0.9 * p,
        z=-0.25 * p,
        zoom=0.12 * p,
        pitch=8 * p,
        focus_y=0.35 * p,
    )


# 07 — Smooth crane-up movement.
def crane_up(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "smoother")
    return _frame(
        t, c,
        y=-0.9 * p,
        z=0.25 * p,
        zoom=-0.12 * p,
        pitch=-8 * p,
        focus_y=-0.35 * p,
    )


# 08 — Fast elevator-style drop.
def elevator_drop(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in")
    peak = smooth_peak(t, 0.4)
    return _frame(
        t, c,
        y=2.4 * p,
        z=0.1 * p,
        zoom=0.5 * p,
        pitch=5 * p,
        blur=1.2 * peak,
        shake=0.12 * peak,
    )


# 09 — Fast elevator-style rise.
def elevator_rise(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_out")
    peak = smooth_peak(t, 0.4)
    return _frame(
        t, c,
        y=-2.2 * p,
        z=-0.1 * p,
        zoom=-0.3 * p,
        pitch=-5 * p,
        blur=1.0 * peak,
    )


# 10 — Spiral dive with rotating camera.
def spiral_dive(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in")
    angle = 2.0 * pi * p
    radius = 0.35 * p
    return _frame(
        t, c,
        x=radius * cos(angle),
        y=1.6 * p,
        z=radius * sin(angle),
        zoom=0.9 * p,
        rotation=360 * p,
        pitch=22 * p,
        blur=0.8 * smooth_peak(t),
    )


# 11 — Corkscrew rise.
def corkscrew_rise(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_out")
    angle = 2.0 * pi * p
    radius = 0.3 * p
    return _frame(
        t, c,
        x=radius * cos(angle),
        y=-1.5 * p,
        z=radius * sin(angle),
        zoom=-0.25 * p,
        rotation=-360 * p,
        pitch=-16 * p,
        blur=0.6 * smooth_peak(t),
    )


# 12 — Top-down dive, like a drone descending.
def top_down_dive(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in_out")
    return _frame(
        t, c,
        y=1.1 * p,
        z=1.8 * p,
        zoom=1.1 * p,
        pitch=75 * p,
        blur=0.65 * smooth_peak(t),
        focus_y=0.6 * p,
    )


# 13 — Low-angle vertical rise.
def low_angle_rise(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_out")
    return _frame(
        t, c,
        y=-1.4 * p,
        z=0.8 * p,
        zoom=0.4 * p,
        pitch=-35 * p,
        blur=0.5 * smooth_peak(t),
        focus_y=-0.5 * p,
    )


# 14 — Vertical whip downward.
def vertical_whip_down(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_in")
    peak = smooth_peak(t, 0.3)
    return _frame(
        t, c,
        y=2.5 * p,
        z=0.2 * p,
        zoom=0.7 * p,
        rotation=8 * sin(pi * p),
        pitch=28 * p,
        blur=1.5 * peak,
        shake=0.15 * peak,
    )


# 15 — Vertical whip upward.
def vertical_whip_up(t: float, c: VerticalConfig) -> CameraFrame:
    p = ease(t, "ease_out")
    peak = smooth_peak(t, 0.3)
    return _frame(
        t, c,
        y=-2.3 * p,
        z=-0.15 * p,
        zoom=-0.35 * p,
        rotation=-7 * sin(pi * p),
        pitch=-24 * p,
        blur=1.3 * peak,
        shake=0.1 * peak,
    )


TRANSITIONS: Dict[str, Callable] = {
    "vertical_dive": vertical_dive,
    "vertical_rise": vertical_rise,
    "dive_through": dive_through,
    "rise_reveal": rise_reveal,
    "drop_reveal": drop_reveal,
    "crane_down": crane_down,
    "crane_up": crane_up,
    "elevator_drop": elevator_drop,
    "elevator_rise": elevator_rise,
    "spiral_dive": spiral_dive,
    "corkscrew_rise": corkscrew_rise,
    "top_down_dive": top_down_dive,
    "low_angle_rise": low_angle_rise,
    "vertical_whip_down": vertical_whip_down,
    "vertical_whip_up": vertical_whip_up,
}


class VerticalDiveEngine:
    """Samples a named transition into camera frames."""

    def __init__(self, config: Optional[VerticalConfig] = None):
        self.config = config or VerticalConfig()

    def sample(self, name: str, t: float) -> CameraFrame:
        if name not in TRANSITIONS:
            available = ", ".join(sorted(TRANSITIONS))
            raise KeyError(f"Unknown transition '{name}'. Available: {available}")

        if not 0.0 <= t <= 1.0:
            raise ValueError("t must be between 0.0 and 1.0")

        return TRANSITIONS[name](t, self.config)

    def render_path(self, name: str, fps: int = 30):
        if fps <= 0:
            raise ValueError("fps must be greater than zero")

        total_frames = max(2, round(self.config.duration * fps))
        return [
            self.sample(name, i / (total_frames - 1))
            for i in range(total_frames)
        ]

    @staticmethod
    def names():
        return list(TRANSITIONS.keys())


def self_test():
    engine = VerticalDiveEngine(
        VerticalConfig(duration=1.2, intensity=1.0)
    )

    assert len(engine.names()) == 15

    for name in engine.names():
        start = engine.sample(name, 0.0)
        middle = engine.sample(name, 0.5)
        end = engine.sample(name, 1.0)

        assert start.progress == 0.0
        assert end.progress == 1.0
        assert middle.zoom > 0.0
        assert middle.time >= 0.0

    path = engine.render_path("spiral_dive", fps=30)
    assert len(path) >= 2

    return {
        "status": "passed",
        "transition_count": len(engine.names()),
        "sample_frames": len(path),
    }


if __name__ == "__main__":
    print(self_test())
