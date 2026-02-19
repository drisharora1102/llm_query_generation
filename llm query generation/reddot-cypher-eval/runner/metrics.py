"""Metric helpers for RedDot Cypher eval runs."""

from __future__ import annotations

import json
import math
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Iterable, List


def _safe_rate(numerator: int, denominator: int) -> float:
    if denominator == 0:
        return 0.0
    return numerator / denominator


def _percentile(values: List[float], p: float) -> float | None:
    if not values:
        return None
    sorted_values = sorted(values)
    if len(sorted_values) == 1:
        return float(sorted_values[0])

    rank = (p / 100.0) * (len(sorted_values) - 1)
    lower = math.floor(rank)
    upper = math.ceil(rank)
    if lower == upper:
        return float(sorted_values[lower])
    weight = rank - lower
    return float(sorted_values[lower] * (1 - weight) + sorted_values[upper] * weight)


def summarize_results(records: Iterable[Dict[str, Any]], max_attempts: int = 3) -> Dict[str, Any]:
    by_model: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    record_list = list(records)
    for record in record_list:
        by_model[record["model_name"]].append(record)

    per_model: Dict[str, Dict[str, Any]] = {}

    for model_name, model_records in by_model.items():
        total_cases = len(model_records)
        success_at_1 = 0
        success_at_le_3 = 0
        failed_after_3 = 0
        empty_results = 0

        retries: List[int] = []
        llm_latencies: List[float] = []
        db_latencies: List[float] = []
        end_to_end_latencies: List[float] = []

        failure_attempt_counts: Dict[str, int] = defaultdict(int)

        for record in model_records:
            attempts = record.get("attempts", [])
            retries.append(max(0, len(attempts) - 1))

            end_to_end = record.get("end_to_end_ms")
            if isinstance(end_to_end, (int, float)):
                end_to_end_latencies.append(float(end_to_end))

            for attempt in attempts:
                llm_latency = attempt.get("llm_latency_ms")
                if isinstance(llm_latency, (int, float)):
                    llm_latencies.append(float(llm_latency))

                db_latency = attempt.get("db_latency_ms")
                if isinstance(db_latency, (int, float)):
                    db_latencies.append(float(db_latency))

                error_type = attempt.get("error_type")
                if error_type:
                    failure_attempt_counts[error_type] += 1

            final_status = record.get("final_status")
            if final_status == "success":
                success_at_le_3 += 1
                if attempts and attempts[0].get("error_type") is None:
                    success_at_1 += 1
                if record.get("result_count", 0) == 0:
                    empty_results += 1
            else:
                failed_after_3 += 1

        total_failure_attempts = sum(failure_attempt_counts.values())
        failure_breakdown = {
            key: {
                "count": count,
                "rate_of_failure_attempts": _safe_rate(count, total_failure_attempts),
            }
            for key, count in sorted(failure_attempt_counts.items(), key=lambda kv: kv[0])
        }

        per_model[model_name] = {
            "total_cases": total_cases,
            "max_attempts": max_attempts,
            "success_at_1": {
                "count": success_at_1,
                "rate": _safe_rate(success_at_1, total_cases),
            },
            "success_at_le_3": {
                "count": success_at_le_3,
                "rate": _safe_rate(success_at_le_3, total_cases),
            },
            "failed_after_3": {
                "count": failed_after_3,
                "rate": _safe_rate(failed_after_3, total_cases),
            },
            "avg_retries_per_request": _safe_rate(sum(retries), len(retries)) if retries else 0.0,
            "empty_result_rate": _safe_rate(empty_results, success_at_le_3) if success_at_le_3 else 0.0,
            "latency_ms": {
                "llm_generation": {
                    "p50": _percentile(llm_latencies, 50),
                    "p95": _percentile(llm_latencies, 95),
                },
                "db_execution": {
                    "p50": _percentile(db_latencies, 50),
                    "p95": _percentile(db_latencies, 95),
                },
                "end_to_end": {
                    "p50": _percentile(end_to_end_latencies, 50),
                    "p95": _percentile(end_to_end_latencies, 95),
                },
            },
            "failure_type_breakdown": failure_breakdown,
        }

    return {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "total_records": len(record_list),
        "models": sorted(by_model.keys()),
        "per_model": per_model,
    }


def load_results(path: Path) -> List[Dict[str, Any]]:
    records: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if not stripped:
                continue
            records.append(json.loads(stripped))
    return records


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Summarize RedDot eval results.jsonl")
    parser.add_argument("results", type=Path, help="Path to results.jsonl")
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--output", type=Path, default=None, help="Path to summary.json")
    args = parser.parse_args()

    records = load_results(args.results)
    summary = summarize_results(records, max_attempts=args.max_attempts)

    output_path = args.output or args.results.with_name("summary.json")
    output_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote summary to {output_path}")


if __name__ == "__main__":
    main()
