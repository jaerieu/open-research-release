"""Offline recheck of released aggregates. No device or external connections."""
import json
from decimal import Decimal
from math import isclose
from pathlib import Path
import statistics


def near(a, b, tolerance):
    if not isclose(a, b, rel_tol=0, abs_tol=tolerance):
        raise ValueError(f"{a} differs from {b} by more than {tolerance}")


def verify(agg):
    rates = {}
    for label, channel in agg["intervals"].items():
        diffs = []
        for duration, frequency in channel["interval_histogram_ms"].items():
            x = Decimal(duration)
            if not x.is_finite() or x <= 0 or type(frequency) is not int or not (1 <= frequency <= 10000):
                raise ValueError("invalid sampling interval histogram")
            diffs.extend([x] * frequency)
        near(len(diffs) + 1, channel["n"], 0)
        rate = float(1000 / statistics.mean(diffs))
        jitter = float(statistics.pstdev(diffs))
        near(rate, channel["reported_rate_hz"], 0.0051)
        near(jitter, channel["reported_jitter_ms"], 0.000501)
        rates[label] = {"n": len(diffs)+1, "rate_hz": round(rate, 7),
                        "timestamp_jitter_ms": round(jitter, 8)}
    for sample in agg["tinyml_legacy"].values():
        near(sample["fp32_latency_us"]/sample["int8_latency_us"], sample["int8_speedup"], 0.001)
        near(sample["params"], 16*(3*5+1)+32*17+4*33, 0)
    for records in agg["llm_cpu"].values():
        for x in records:
            if x["backends"] != "CPU" or len(x["samples_ts"]) != 3:
                raise ValueError("unexpected inference regime")
            near(statistics.mean(x["samples_ts"]), x["avg_ts"], 0.00051)
            near(statistics.stdev(x["samples_ts"]), x["stddev_ts"], 0.001)
    event = agg["event"]
    reductions = {f"{hz}Hz_{size}B": round(100*(1-event["tier0_payload_bytes"]/(hz*size*60)), 4)
                  for hz, size in ((400,16),(100,16),(100,6))}
    near(event["naive_continuous_400hz_60s_bytes"], 400*16*60, 0)
    near(event["bandwidth_reduction_pct_per_min_if_1_event"], reductions["400Hz_16B"], 0.000051)
    return {"rates": rates, "one_event_scenario_payload_reduction_percent": reductions,
            "rows": sum(x["n"] for x in rates.values()),
            "legacy_tinyml_ratios": "consistent", "cpu_throughput_summaries": "consistent"}


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("aggregates.json").read_text())
    print(json.dumps(verify(data), indent=2, sort_keys=True))
