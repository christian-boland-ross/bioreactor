# Converts simulator summary packets into the reference payload format:
#     {"temp": ..., "ph": ..., "rpm": ..., "elapsed_ms": ...}

import json

# Simulator timestamps are Unix seconds, so elapsed time is measured from
# the start of the first window received.
_start_time = None


def convert_payload(payload_bytes: bytes) -> bytes:
    """Takes a simulator summary payload and returns a reference payload."""

    global _start_time

    data = json.loads(payload_bytes.decode("utf-8"))

    try:
        if _start_time is None:
            _start_time = data["window"]["start"]

        converted = {
            "temp": data["temperature_C"]["mean"],
            "ph": data["pH"]["mean"],
            "rpm": round(data["rpm"]["mean"]),
            "elapsed_ms": (data["window"]["end"] - _start_time) * 1000,
        }
    except (KeyError, TypeError) as error:
        raise ValueError("payload is not a simulator summary") from error

    return json.dumps(converted).encode("utf-8")