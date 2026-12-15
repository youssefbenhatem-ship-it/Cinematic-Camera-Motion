
"""
CINEMATIC CAMERA TRANSITION ENGINE X
Module: transitions/zoom_push.py
Version: 1.0.0

15 Professional Zoom & Push Camera Transitions.

Features:
- Variable duration and intensity
- Cinematic easing curves
- Camera depth movement
- FOV animation
- Focus-distance offsets
- Directional velocity estimation
- Motion-blur intensity metadata
- Impact and overshoot controls

Coordinate convention:
X = horizontal
Y = vertical
Z = forward camera movement

IMPORTANT:
This module generates camera-motion data.
A renderer must apply the returned offsets to actual footage
or a 2D / 2.5D / 3D scene.
"""

from __future__ import annotations

from dataclasses import dataclass
from math import sin, cos, pi, exp
from typing import Callable, Dict, Iterator


# ============================================================
# 1. DATA STRUCTURES
# ============================================================

@dataclass(frozen=True)
class CameraOffset:
    """Camera transform offsets relative to the base camera."""

    x: float = 0.0
    y: float = 0.0
    z: float = 0.0

    yaw: float = 0.0
    pitch: float = 0.0
    roll: float = 0.0

    fov: float = 0.0
    focus: float = 0.0


@dataclass(frozen=True)
class ZoomPushConfig:
    duration: float = 1.0
    intensity: float = 1.0

    easing: str = "cinematic"

    motion_blur: bool = True
    max_blur: float = 1.0

    overshoot: float = 0.0
    seed: int = 7

    def validate(self) -> None:
        if self.duration <= 0:
            raise ValueError("duration must be greater than zero")

        if not 0.0 <= self.intensity <= 3.0:
            raise ValueError("intensity must be between 0 and 3")

        if not 0.0 <= self.max_blur <= 1.0:
            raise ValueError("max_blur must be between 0 and 1")

        if not 0.0 <= self.overshoot <= 2.0:
            raise ValueError("overshoot must be between 0 and 2")


@dataclass(frozen=True)
class ZoomPushFrame:
    time: float
    progress: float

    offset: CameraOffset

    velocity: float
    motion_blur: float
    impact: float

    transition: str


# ============================================================
# 2. MATH UTILITIES
# ============================================================

def clamp(value: float, low=0.0, high=1.0) -> float:
    return max(low, min(high, value))


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def smootherstep(t: float) -> float:
    t = clamp(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def cubic_in(t: float) -> float:
    return clamp(t) ** 3


def cubic_out(t: float) -> float:
    return 1.0 - (1.0 - clamp(t)) ** 3


def quint_in_out(t: float) -> float:
    t = clamp(t)

    if t < 0.5:
        return 16.0 * t ** 5

    return 1.0 - ((-2.0 * t + 2.0) ** 5) / 2.0


def exponential_in(t: float) -> float:
    t = clamp(t)
    return 0.0 if t == 0 else 2 ** (10 * t - 10)


def exponential_out(t: float) -> float:
    t = clamp(t)
    return 1.0 if t == 1 else 1.0 - 2 ** (-10 * t)


def back_out(t: float, amount=1.4) -> float:
    t = clamp(t)

    c1 = amount
    c3 = c1 + 1

    return (
        1
        + c3 * (t - 1) ** 3
        + c1 * (t - 1) ** 2
    )


def elastic_out(t: float) -> float:
    t = clamp(t)

    if t == 0 or t == 1:
        return t

    return (
        2 ** (-10 * t)
        * sin((t * 10 - 0.75) * (2 * pi / 3))
        + 1
    )


EASINGS: Dict[str, Callable[[float], float]] = {
    "linear": lambda t: clamp(t),
    "smooth": smootherstep,
    "cinematic": quint_in_out,
    "ease_in": cubic_in,
    "ease_out": cubic_out,
    "exponential_in": exponential_in,
    "exponential_out": exponential_out,
    "back": back_out,
    "elastic": elastic_out,
}


def envelope(t: float) -> float:
    """Smooth transition envelope: 0 at start/end, 1 at midpoint."""
    return sin(pi * clamp(t)) ** 2


def bell_curve(t: float, power=1.0) -> float:
    return envelope(t) ** power


def smooth_pulse(t: float, frequency=2.0) -> float:
    return envelope(t) * sin(2 * pi * frequency * t)


def gaussian(t: float, center=0.5, width=0.15) -> float:
    if width <= 0:
        raise ValueError("width must be greater than zero")

    return exp(-((t - center) ** 2) / (2 * width ** 2))


# ============================================================
# 3. CAMERA OFFSET UTILITIES
# ============================================================

def make_offset(
    x=0.0,
    y=0.0,
    z=0.0,
    yaw=0.0,
    pitch=0.0,
    roll=0.0,
    fov=0.0,
    focus=0.0,
    intensity=1.0
) -> CameraOffset:

    return CameraOffset(
        x=x * intensity,
        y=y * intensity,
        z=z * intensity,
        yaw=yaw * intensity,
        pitch=pitch * intensity,
        roll=roll * intensity,
        fov=fov * intensity,
        focus=focus * intensity,
    )


# ============================================================
# 4. THE 15 PROFESSIONAL TRANSITIONS
# ============================================================

def cinematic_push_in(t: float, k: float, cfg: ZoomPushConfig):
    """
    01 — Cinematic Push In

    Controlled forward camera movement.
    Designed for dramatic subject emphasis.
    """

    e = envelope(t)
    travel = smootherstep(t)

    return make_offset(
        z=2.8 * e + 0.8 * travel * e,
        fov=8.0 * e,
        focus=-0.5 * e,
        intensity=k
    )


def reverse_pull_out(t: float, k: float, cfg: ZoomPushConfig):
    """
    02 — Reverse Pull Out

    Camera retreats while widening the field of view.
    """

    e = envelope(t)

    return make_offset(
        z=-3.5 * e,
        fov=-13.0 * e,
        focus=1.0 * e,
        intensity=k
    )


def crash_zoom(t: float, k: float, cfg: ZoomPushConfig):
    """
    03 — Crash Zoom

    Aggressive zoom impulse with a short impact peak.
    """

    impact = gaussian(t, 0.5, 0.11)

    return make_offset(
        z=4.0 * impact,
        fov=25.0 * impact,
        focus=-1.8 * impact,
        intensity=k
    )


def snap_zoom(t: float, k: float, cfg: ZoomPushConfig):
    """
    04 — Snap Zoom

    Extremely fast zoom impulse with a controlled recovery.
    """

    attack = exp(-((t - 0.38) / 0.12) ** 2)
    recovery = exp(-((t - 0.67) / 0.19) ** 2)

    amount = clamp(attack - 0.25 * recovery, 0.0, 1.0)

    return make_offset(
        z=3.0 * amount,
        fov=20.0 * amount,
        roll=2.0 * amount,
        intensity=k
    )


def punch_in(t: float, k: float, cfg: ZoomPushConfig):
    """
    05 — Punch In

    Short, forceful forward punch.
    """

    impact = gaussian(t, 0.5, 0.17)

    return make_offset(
        z=3.2 * impact,
        fov=16.0 * impact,
        pitch=-2.0 * impact,
        intensity=k
    )


def punch_out(t: float, k: float, cfg: ZoomPushConfig):
    """
    06 — Punch Out

    Sudden backward camera impulse.
    """

    impact = gaussian(t, 0.5, 0.16)

    return make_offset(
        z=-3.0 * impact,
        fov=-18.0 * impact,
        pitch=2.0 * impact,
        intensity=k
    )


def dolly_zoom(t: float, k: float, cfg: ZoomPushConfig):
    """
    07 — Dolly Zoom / Vertigo

    Camera depth and FOV move in opposite directions.

    True Vertigo effect requires a renderer that supports
    perspective projection and an appropriate subject distance.
    """

    e = quint_in_out(t)
    e = envelope(t) * e

    return make_offset(
        z=3.0 * e,
        fov=-24.0 * e,
        focus=-1.2 * e,
        intensity=k
    )


def focal_breath(t: float, k: float, cfg: ZoomPushConfig):
    """
    08 — Focal Breathing

    Subtle lens breathing for elegant transitions.
    """

    e = envelope(t)

    return make_offset(
        z=0.35 * e,
        fov=5.5 * e,
        focus=-0.8 * e,
        intensity=k
    )


def zoom_whip(t: float, k: float, cfg: ZoomPushConfig):
    """
    09 — Zoom Whip

    Rapid zoom with directional rotation.
    """

    e = envelope(t)
    direction = sin(2 * pi * t)

    return make_offset(
        z=2.8 * e,
        fov=21.0 * e,
        yaw=12.0 * direction * e,
        roll=8.0 * direction * e,
        intensity=k
    )


def zoom_arc(t: float, k: float, cfg: ZoomPushConfig):
    """
    10 — Zoom Arc

    Forward push combined with a curved camera path.
    """

    e = envelope(t)

    return make_offset(
        x=1.4 * sin(pi * t) * e,
        z=2.5 * e,
        yaw=22.0 * sin(pi * t) * e,
        roll=-5.0 * sin(pi * t) * e,
        fov=10.0 * e,
        intensity=k
    )


def zoom_ramp(t: float, k: float, cfg: ZoomPushConfig):
    """
    11 — Zoom Speed Ramp

    Slow approach, fast center acceleration, smooth exit.
    """

    acceleration = sin(pi * t) ** 4
    e = envelope(t)

    return make_offset(
        z=3.8 * acceleration * e,
        fov=17.0 * acceleration * e,
        intensity=k
    )


def impact_zoom(t: float, k: float, cfg: ZoomPushConfig):
    """
    12 — Impact Zoom

    Zoom impulse with a configurable overshoot response.
    """

    main = gaussian(t, 0.48, 0.12)
    rebound = gaussian(t, 0.72, 0.10)

    amount = main - cfg.overshoot * 0.35 * rebound

    return make_offset(
        z=3.5 * amount,
        fov=19.0 * amount,
        roll=4.0 * (main - rebound),
        intensity=k
    )


def tunnel_push(t: float, k: float, cfg: ZoomPushConfig):
    """
    13 — Tunnel Push

    Aggressive depth push with a progressive FOV expansion.

    Requires suitable 3D geometry or layered footage
    for a convincing tunnel / pass-through result.
    """

    e = quint_in_out(t)
    e = envelope(t) * e

    return make_offset(
        z=5.0 * e,
        fov=30.0 * e,
        focus=-2.0 * e,
        pitch=-3.0 * e,
        intensity=k
    )


def micro_push(t: float, k: float, cfg: ZoomPushConfig):
    """
    14 — Micro Push

    Restrained camera movement for premium editorial cuts.
    """

    e = envelope(t)

    return make_offset(
        z=0.8 * e,
        fov=3.0 * e,
        focus=-0.2 * e,
        intensity=k
    )


def elastic_zoom(t: float, k: float, cfg: ZoomPushConfig):
    """
    15 — Elastic Zoom

    Spring-like zoom response with controlled overshoot.
    """

    e = envelope(t)
    spring = elastic_out(t)

    amount = e * spring

    return make_offset(
        z=3.0 * amount,
        fov=18.0 * amount,
        roll=3.0 * smooth_pulse(t, 2),
        intensity=k
    )


# ============================================================
# 5. TRANSITION REGISTRY
# ============================================================

ZOOM_PUSH_TRANSITIONS: Dict[
    str,
    Callable[[float, float, ZoomPushConfig], CameraOffset]
] = {
    "cinematic_push_in": cinematic_push_in,
    "reverse_pull_out": reverse_pull_out,
    "crash_zoom": crash_zoom,
    "snap_zoom": snap_zoom,
    "punch_in": punch_in,
    "punch_out": punch_out,
    "dolly_zoom": dolly_zoom,
    "focal_breath": focal_breath,
    "zoom_whip": zoom_whip,
    "zoom_arc": zoom_arc,
    "zoom_ramp": zoom_ramp,
    "impact_zoom": impact_zoom,
    "tunnel_push": tunnel_push,
    "micro_push": micro_push,
    "elastic_zoom": elastic_zoom,
}


# ============================================================
# 6. ENGINE
# ============================================================

class ZoomPushEngine:
    """
    Evaluates Zoom & Push transitions and returns camera frames.

    Usage:
        engine = ZoomPushEngine()

        config = ZoomPushConfig(
            duration=1.2,
            intensity=1.3
        )

        frame = engine.evaluate(
            "crash_zoom",
            progress=0.5,
            config=config
        )
    """

    def __init__(self):
        self.transitions = dict(ZOOM_PUSH_TRANSITIONS)

    def available_transitions(self):
        return tuple(sorted(self.transitions.keys()))

    def evaluate(
        self,
        name: str,
        progress: float,
        config: ZoomPushConfig | None = None
    ) -> ZoomPushFrame:

        config = config or ZoomPushConfig()
        config.validate()

        if name not in self.transitions:
            raise ValueError(
                f"Unknown transition '{name}'. "
                f"Available: {self.available_transitions()}"
            )

        t = clamp(progress)

        if config.easing not in EASINGS:
            raise ValueError(
                f"Unknown easing '{config.easing}'. "
                f"Available: {tuple(EASINGS.keys())}"
            )

        eased_t = EASINGS[config.easing](t)

        offset = self.transitions[name](
            eased_t,
            config.intensity,
            config
        )

        # Numerical velocity estimate.
        epsilon = 0.001

        t1 = clamp(t - epsilon)
        t2 = clamp(t + epsilon)

        p1 = self.transitions[name](
            EASINGS[config.easing](t1),
            config.intensity,
            config
        )

        p2 = self.transitions[name](
            EASINGS[config.easing](t2),
            config.intensity,
            config
        )

        delta_time = max(
            1e-9,
            (t2 - t1) * config.duration
        )

        velocity = (
            abs(p2.z - p1.z)
            + abs(p2.x - p1.x)
            + abs(p2.y - p1.y)
        ) / delta_time

        blur = 0.0

        if config.motion_blur:
            blur = clamp(
                velocity / 18.0,
                0.0,
                config.max_blur
            )

        impact = clamp(
            abs(offset.z) / 5.0,
            0.0,
            1.0
        )

        return ZoomPushFrame(
            time=t * config.duration,
            progress=t,
            offset=offset,
            velocity=velocity,
            motion_blur=blur,
            impact=impact,
            transition=name
        )

    def render_samples(
        self,
        name: str,
        fps: int = 60,
        config: ZoomPushConfig | None = None
    ) -> Iterator[ZoomPushFrame]:

        config = config or ZoomPushConfig()
        config.validate()

        if fps <= 0:
            raise ValueError("fps must be greater than zero")

        total_frames = max(
            2,
            round(config.duration * fps)
        )

        for index in range(total_frames + 1):
            progress = index / total_frames

            yield self.evaluate(
                name=name,
                progress=progress,
                config=config
            )


# ============================================================
# 7. PROFESSIONAL PRESETS
# ============================================================

ZOOM_PUSH_PRESETS = {
    "hero_push": {
        "transition": "cinematic_push_in",
        "duration": 1.25,
        "intensity": 1.15,
        "easing": "cinematic",
        "overshoot": 0.0
    },

    "aggressive_crash": {
        "transition": "crash_zoom",
        "duration": 0.55,
        "intensity": 1.45,
        "easing": "exponential_out",
        "overshoot": 0.0
    },

    "premium_reveal": {
        "transition": "reverse_pull_out",
        "duration": 1.6,
        "intensity": 0.9,
        "easing": "smooth",
        "overshoot": 0.0
    },

    "fpv_zoom_whip": {
        "transition": "zoom_whip",
        "duration": 0.75,
        "intensity": 1.35,
        "easing": "cinematic",
        "overshoot": 0.0
    },

    "vertigo_effect": {
        "transition": "dolly_zoom",
        "duration": 1.5,
        "intensity": 1.0,
        "easing": "cinematic",
        "overshoot": 0.0
    },

    "impact_rebound": {
        "transition": "impact_zoom",
        "duration": 0.7,
        "intensity": 1.25,
        "easing": "smooth",
        "overshoot": 0.8
    },

    "subtle_editorial": {
        "transition": "micro_push",
        "duration": 1.1,
        "intensity": 0.8,
        "easing": "cinematic",
        "overshoot": 0.0
    }
}


def create_preset(
    preset_name: str
) -> tuple[str, ZoomPushConfig]:

    if preset_name not in ZOOM_PUSH_PRESETS:
        raise ValueError(
            f"Unknown preset '{preset_name}'. "
            f"Available: {tuple(ZOOM_PUSH_PRESETS.keys())}"
        )

    data = ZOOM_PUSH_PRESETS[preset_name].copy()

    transition_name = data.pop("transition")

    config = ZoomPushConfig(**data)

    return transition_name, config


# ============================================================
# 8. SELF-TEST
# ============================================================

def self_test() -> None:

    engine = ZoomPushEngine()

    assert len(engine.available_transitions()) == 15

    config = ZoomPushConfig(
        duration=1.0,
        intensity=1.0
    )

    for name in engine.available_transitions():

        frames = list(
            engine.render_samples(
                name=name,
                fps=30,
                config=config
            )
        )

        assert len(frames) >= 2

        for frame in frames:
            assert 0.0 <= frame.progress <= 1.0
            assert frame.motion_blur >= 0.0
            assert frame.offset.fov == frame.offset.fov

    print("ZoomPushEngine: ALL 15 TRANSITIONS PASSED BASIC TESTS.")


# ============================================================
# 9. EXAMPLE
# ============================================================

if __name__ == "__main__":

    engine = ZoomPushEngine()

    transition_name, config = create_preset(
        "aggressive_crash"
    )

    print("CINEMATIC CAMERA TRANSITION ENGINE X")
    print("Transition:", transition_name)
    print("Duration:", config.duration)
    print("Intensity:", config.intensity)

    for frame in engine.render_samples(
        name=transition_name,
        fps=60,
        config=config
    ):

        print(
            f"{frame.time:0.3f}s | "
            f"Z={frame.offset.z:0.3f} | "
            f"FOV={frame.offset.fov:0.2f} | "
            f"Velocity={frame.velocity:0.2f} | "
            f"Blur={frame.motion_blur:0.2f}"
        )

    self_test()
