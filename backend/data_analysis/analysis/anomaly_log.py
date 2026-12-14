import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path


LOG_PATH = Path(__file__).resolve().parents[2] / "data" / "test_anomaly_log.json"
_RUN_ID = uuid.uuid4().hex
_logged_anomalies = set()
_lock = threading.Lock()

ANOMALY_TYPES = {
    "modified z-score": "point",
    "mahalanobis": "point",
    "regression residual": "contextual",
    "ewma shift up": "collective",
    "ewma shift down": "collective",
}


def log_anomalies(anomalies, rows):
    """Append newly detected anomalies, avoiding repeats during this process run."""

    with _lock:
        new_records = []
        new_keys = []
        collective_updates = {}
        for anomaly in anomalies:
            key = (anomaly["method"], anomaly["sensor"], anomaly["elapsed_ms"])
            end_index = anomaly.get("end_index", anomaly["index"])
            reading_values = [
                {
                    "elapsed_ms": row["elapsed_ms"],
                    "temp": row["temp"],
                    "ph": row["ph"],
                    "rpm": row["rpm"],
                }
                for row in rows[anomaly["index"]:end_index + 1]
            ]
            record = {
                **anomaly,
                "anomaly_type": ANOMALY_TYPES[anomaly["method"]],
                "reading_values": reading_values,
                "run_id": _RUN_ID,
                "detected_at": datetime.now(timezone.utc).isoformat(),
            }

            if key in _logged_anomalies:
                if record["anomaly_type"] == "collective":
                    collective_updates[key] = record
                continue

            new_keys.append(key)
            new_records.append(record)

        if not new_records and not collective_updates:
            return

        if LOG_PATH.exists():
            text = LOG_PATH.read_text(encoding="utf-8")
            saved = json.loads(text) if text.strip() else []
            if not isinstance(saved, list):
                raise ValueError(f"Anomaly log must contain a JSON list: {LOG_PATH}")
        else:
            saved = []

        changed = False
        for saved_record in saved:
            if saved_record.get("run_id") != _RUN_ID:
                continue

            key = (
                saved_record.get("method"),
                saved_record.get("sensor"),
                saved_record.get("elapsed_ms"),
            )
            update = collective_updates.get(key)
            if update is None:
                continue

            saved_values = saved_record["reading_values"]
            known_times = {reading["elapsed_ms"] for reading in saved_values}
            new_values = [
                reading
                for reading in update["reading_values"]
                if reading["elapsed_ms"] not in known_times
            ]
            if new_values:
                saved_values.extend(new_values)
                saved_record["end_elapsed_ms"] = update["end_elapsed_ms"]
                saved_record["end_index"] = update["end_index"]
                saved_record["score"] = max(saved_record["score"], update["score"])
                saved_record["last_updated_at"] = update["detected_at"]
                changed = True

        saved.extend(new_records)
        changed = changed or bool(new_records)
        if not changed:
            return

        LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = LOG_PATH.with_suffix(LOG_PATH.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(saved, file, indent=2)
        temporary_path.replace(LOG_PATH)
        _logged_anomalies.update(new_keys)
