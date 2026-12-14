import time
from collections import Counter
from datetime import datetime, timezone

from data_analysis.analysis import baseline


def create_dashboard_packet(
    temperature: float | None,
    ph: float | None,
    stirring_speed: int,
):
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "temperature": temperature,
        "ph": ph,
        "stirringSpeed": stirring_speed,
    }


def create_gateway_status_packet(status):
    return {"type": "gateway_status", "status": status}


LIMIT_SIGMAS = 3.5      # same limit the detectors use
MAD_TO_SD = 0.6745

# The detectors do not output "kind", so it is looked up from the method name
KIND = {
    "modified z-score": "point",
    "mahalanobis": "point",
    "regression residual": "contextual",
    "ewma shift up": "collective",
    "ewma shift down": "collective",
}


def envelope(packet_type, data):
    return {
        "type": packet_type,
        "version": 1,
        "sent_at": int(time.time() * 1000),
        "data": data,
    }


def baseline_packet(updated, reason, sensor):
    """reason and sensor come from baseline.update_baseline(),
    or ("none", None) before the first attempt."""

    current = baseline.get_baseline()

    if current is None:
        return envelope("baseline", {
            "exists": False,
            "updated": False,
            "reason": reason,
            "reason_sensor": sensor,
            "training_rows": None,
            "training_fraction": None,
            "training_window": None,
            "sensors": None,
        })

    sensors = {}
    for s in baseline.SENSORS:
        v = current["variables"][s]
        half_width = LIMIT_SIGMAS * v["mad"] / MAD_TO_SD
        sensors[s] = {
            "mean": v["mean"],
            "sd": v["sd"],
            "median": v["median"],
            "mad": v["mad"],
            "lower_limit": v["median"] - half_width,
            "upper_limit": v["median"] + half_width,
        }

    return envelope("baseline", {
        "exists": True,
        "updated": updated,
        "reason": reason,
        "reason_sensor": sensor,
        "training_rows": current["training_rows"],
        "training_fraction": current["training_fraction"],
        "training_window": current["training_window"],
        "sensors": sensors,
    })


def analysis_packet(rows, anomalies):
    items = []
    for a in anomalies:
        sensor = a["sensor"]
        collective = "end_elapsed_ms" in a

        # Only single-reading, single-sensor anomalies get a dot value
        value = None
        if sensor != "all" and not collective:
            value = rows[a["index"]][sensor]

        items.append({
            "kind": KIND[a["method"]],
            "method": a["method"],
            "sensor": sensor,
            "elapsed_ms": a["elapsed_ms"],
            "end_elapsed_ms": a.get("end_elapsed_ms"),
            "value": value,
            "score": round(a["score"], 2),
        })

    window = None
    if rows:
        window = {"from_ms": rows[0]["elapsed_ms"], "to_ms": rows[-1]["elapsed_ms"]}

    return envelope("analysis", {
        "baseline_exists": baseline.get_baseline() is not None,
        "window": window,
        "reading_count": len(rows),
        "anomalies": items,
        "summary": {
            "total": len(items),
            "by_method": dict(Counter(item["method"] for item in items)),
        },
    })