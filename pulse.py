"""One-pass telemetry audit with a trailing median and median absolute deviation."""
import argparse
import json
import math
from collections import deque
from statistics import median

FLOORS = {"ph": 0.25, "ec": 0.2, "temp": 1.5}


def validate(row, index, previous):
    """Reject bad input before changing any rolling window."""
    t = row.get("time") if isinstance(row, dict) else None
    if type(t) is not int or not 0 <= t <= 253402300799 or (previous is not None and t <= previous):
        raise ValueError(f"Invalid or unordered timestamp: row {index}")
    for key in FLOORS:
        value = row.get(key)
        if type(value) not in (int, float) or not math.isfinite(value):
            raise ValueError(f"Invalid {key}: row {index}")
        if (key == "ph" and not 0 <= value <= 14) or (key == "ec" and value < 0):
            raise ValueError(f"Out of range {key}: row {index}")
    return t


def deviation(series, key, value, t):
    center = median(series)
    mad = median(abs(x - center) for x in series)
    limit = max(FLOORS[key], 4 * 1.4826 * mad)
    if abs(value - center) > limit:
        return dict(kind="deviation", time=t, metric=key, value=value,
                    baseline=center, threshold=round(limit, 6))


def audit(rows, interval=300, window=9):
    if (type(interval) is not int or interval <= 0 or type(window) is not int
            or window < 5 or not isinstance(rows, list)):
        raise ValueError("Expected a list, integer interval > 0, integer window >= 5")
    history = {key: deque(maxlen=window) for key in FLOORS}
    events = []
    last = None
    for i, row in enumerate(rows):
        t = validate(row, i, last)
        if last is not None and t - last > interval * 1.5:
            events.append(dict(kind="gap", time=t, seconds=t-last))
            for series in history.values():
                series.clear()
        last = t
        for key, series in history.items():
            value = row[key]
            if len(series) == window:
                event = deviation(series, key, value, t)
                if event:
                    events.append(event)
            series.append(value)
    return {"samples": len(rows), "events": events}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=argparse.FileType("r", encoding="utf-8"))
    parser.add_argument("--interval", type=int, default=300)
    parser.add_argument("--window", type=int, default=9)
    parser.add_argument("--fail-on-events", action="store_true", help="Exit 1 on anomalies")
    args = parser.parse_args()
    try:
        with args.file:
            result = audit(json.load(args.file), args.interval, args.window)
        print(json.dumps(result, indent=2))
        return 1 if args.fail_on_events and result["events"] else 0
    except (ValueError, OverflowError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    raise SystemExit(main())
