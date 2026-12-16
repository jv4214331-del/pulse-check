"""One-pass telemetry audit with a trailing median and median absolute deviation."""
import argparse
import json
import math
from collections import deque
from statistics import median

FLOORS = {"ph": 0.25, "ec": 0.2, "temp": 1.5}


def audit(rows, interval=300, window=9):
    if interval <= 0 or window < 5 or not isinstance(rows, list):
        raise ValueError("Expected a list, interval > 0, window >= 5")
    history = {key: deque(maxlen=window) for key in FLOORS}
    events = []
    last = None
    for i, row in enumerate(rows):
        t = row.get("time") if isinstance(row, dict) else None
        if type(t) is not int or not 0 <= t <= 253402300799 or (last is not None and t <= last):
            raise ValueError(f"Invalid or unordered timestamp: row {i}")
        if last is not None and t - last > interval * 1.5:
            events.append(dict(kind="gap", time=t, seconds=t-last))
            for series in history.values():
                series.clear()
        last = t
        for key, series in history.items():
            value = row.get(key)
            if type(value) not in (int, float) or not math.isfinite(value):
                raise ValueError(f"Invalid {key}: row {i}")
            if (key == "ph" and not 0 <= value <= 14) or (key == "ec" and value < 0):
                raise ValueError(f"Out of range {key}: row {i}")
            if len(series) == window:
                center = median(series)
                mad = median(abs(x-center) for x in series)
                if abs(value-center) > max(FLOORS[key], 4 * 1.4826 * mad):
                    events.append(dict(kind="deviation", time=t, metric=key,
                                       value=value, baseline=center))
            series.append(value)
    return {"samples": len(rows), "events": events}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=argparse.FileType("r", encoding="utf-8"))
    parser.add_argument("--interval", type=int, default=300)
    parser.add_argument("--window", type=int, default=9)
    args = parser.parse_args()
    try:
        print(json.dumps(audit(json.load(args.file), args.interval, args.window), indent=2))
    except (ValueError, OverflowError) as error:
        parser.error(str(error))
