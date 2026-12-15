
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional
import math


@dataclass
class MotionKeyframe:
    time: float
    value: float


@dataclass
class MotionTrack:
    name: str
    keyframes: List[MotionKeyframe] = field(default_factory=list)
    curve: str = "smooth"

    def evaluate(self, time: float) -> float:
        if not self.keyframes:
            return 0.0

        keys = sorted(self.keyframes, key=lambda item: item.time)

        if time <= keys[0].time:
            return keys[0].value

        if time >= keys[-1].time:
            return keys[-1].value

        for start, end in zip(keys, keys[1:]):
            if start.time <= time <= end.time:
                duration = end.time - start.time
                progress = (time - start.time) / duration

                if self.curve == "smooth":
                    progress = progress * progress * (3 - 2 * progress)
                elif self.curve == "ease_in":
                    progress = progress * progress
                elif self.curve == "ease_out":
                    progress = 1 - (1 - progress) ** 2
                elif self.curve == "ease_in_out":
                    progress = (
                        2 * progress * progress
                        if progress < 0.5
                        else 1 - ((-2 * progress + 2) ** 2) / 2
                    )
                elif self.curve == "linear":
                    pass
                else:
                    raise ValueError(f"Unknown motion curve: {self.curve}")

                return start.value + (end.value - start.value) * progress

        return keys[-1].value


@dataclass
class DirectorConfig:
    duration: float = 2.0
    speed: float = 1.0
    speed_ramp: float = 0.0
    loop: bool = False


class CinematicMotionDirector:
    """Timeline-based controller for cinematic camera motion."""

    def __init__(self, config: Optional[DirectorConfig] = None):
        self.config = config or DirectorConfig()
        self.tracks: Dict[str, MotionTrack] = {}
        self.elapsed = 0.0
        self.playing = False

    def add_track(self, track: MotionTrack) -> None:
        if track.name in self.tracks:
            raise ValueError(f"Track already exists: {track.name}")
        self.tracks[track.name] = track

    def set_track(
        self,
        name: str,
        keyframes: List[MotionKeyframe],
        curve: str = "smooth",
    ) -> None:
        self.tracks[name] = MotionTrack(name, keyframes, curve)

    def play(self) -> None:
        self.elapsed = 0.0
        self.playing = True

    def pause(self) -> None:
        self.playing = False

    def reset(self) -> None:
        self.elapsed = 0.0
        self.playing = False

    def _speed_at(self, progress: float) -> float:
        ramp = max(0.0, min(1.0, self.config.speed_ramp))
        multiplier = 1.0 + ramp * math.sin(math.pi * progress)
        return max(0.01, self.config.speed * multiplier)

    def update(self, dt: float) -> Dict[str, Any]:
        if dt < 0:
            raise ValueError("dt cannot be negative")

        if self.playing:
            progress = min(1.0, self.elapsed / max(self.config.duration, 0.001))
            self.elapsed += dt * self._speed_at(progress)

            if self.elapsed >= self.config.duration:
                if self.config.loop:
                    self.elapsed %= self.config.duration
                else:
                    self.elapsed = self.config.duration
                    self.playing = False

        timeline_time = self.elapsed
        progress = min(
            1.0,
            timeline_time / max(self.config.duration, 0.001),
        )

        values = {
            name: track.evaluate(timeline_time)
            for name, track in self.tracks.items()
        }

        return {
            "time": timeline_time,
            "progress": progress,
            "playing": self.playing,
            "values": values,
        }

    def sample(self, time: float) -> Dict[str, float]:
        return {
            name: track.evaluate(time)
            for name, track in self.tracks.items()
        }


def self_test() -> bool:
    director = CinematicMotionDirector(
        DirectorConfig(duration=2.0, speed=1.0)
    )

    director.set_track(
        "zoom",
        [
            MotionKeyframe(0.0, 1.0),
            MotionKeyframe(2.0, 2.5),
        ],
        curve="smooth",
    )

    director.play()
    result = director.update(1.0)

    assert 0.0 <= result["progress"] <= 1.0
    assert "zoom" in result["values"]
    assert 1.0 <= result["values"]["zoom"] <= 2.5

    director.reset()
    assert director.elapsed == 0.0

    return True


if __name__ == "__main__":
    print("Cinematic Motion Director X")
    print("Self-test:", "SUCCESS" if self_test() else "FAILED")
