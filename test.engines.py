
from __future__ import annotations

import math
import traceback

from transitions.engine_registry import EngineRegistry


class EngineValidator:

    PROGRESS_POINTS = [
        0.0,
        0.25,
        0.5,
        0.75,
        1.0,
    ]

    def __init__(self):
        self.registry = EngineRegistry()
        self.results = []

    def validate_preset(self, preset_name):
        try:
            for progress in self.PROGRESS_POINTS:

                state = self.registry.sample(
                    preset_name,
                    progress,
                )

                values = vars(state)

                for key, value in values.items():
                    if not isinstance(value, (int, float)):
                        raise TypeError(
                            f"{key} is not numeric"
                        )

                    if not math.isfinite(value):
                        raise ValueError(
                            f"{key} contains NaN or Infinity"
                        )

                if state.zoom <= 0:
                    raise ValueError(
                        "Camera zoom must be positive"
                    )

            return {
                "preset": preset_name,
                "status": "PASS",
                "message": "All samples valid",
            }

        except Exception as error:
            return {
                "preset": preset_name,
                "status": "FAIL",
                "message": str(error),
                "traceback": traceback.format_exc(),
            }

    def run(self):
        presets = self.registry.available_presets()

        for preset_name in presets:
            result = self.validate_preset(
                preset_name
            )

            self.results.append(result)

        passed = sum(
            r["status"] == "PASS"
            for r in self.results
        )

        failed = len(self.results) - passed

        report = {
            "total": len(self.results),
            "passed": passed,
            "failed": failed,
            "results": self.results,
        }

        return report


if __name__ == "__main__":

    validator = EngineValidator()
    report = validator.run()

    print("\nCINEMATIC ENGINE VALIDATION")
    print("=" * 40)

    for result in report["results"]:
        print(
            f"{result['status']:6} | "
            f"{result['preset']} | "
            f"{result['message']}"
        )

    print("=" * 40)

    print("Total:", report["total"])
    print("Passed:", report["passed"])
    print("Failed:", report["failed"])
