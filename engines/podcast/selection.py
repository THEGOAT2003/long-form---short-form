"""Choose evenly distributed, non-overlapping podcast clips."""

import math


def evenly_spaced_starts(source_duration: float, duration: float, count: int) -> list[float]:
    if not math.isfinite(duration) or duration < 0.1:
        raise ValueError("Clip duration must be at least 0.1 seconds.")
    if count < 1:
        raise ValueError("Clip count must be at least one.")
    if count > source_duration / duration:
        raise ValueError(
            f"A {source_duration:.3f}-second video cannot fit {count} "
            f"non-overlapping clips of {duration:g} seconds."
        )

    last_start = source_duration - duration
    if count == 1:
        return [last_start / 2]
    return [last_start * index / (count - 1) for index in range(count)]
