"""Evaluation harness for Cypher generation reliability and latency."""

from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List

from llm_clients.gemini import GeminiClient
from llm_clients.llama import LlamaClient
from llm_clients.mistral import MistralClient
from llm_clients.qwen import QwenClient
from metrics import summarize_results

if TYPE_CHECKING:
    from neo4j_client import Neo4jClient


def load_text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def load_eval_set(path: Path) -> List[Dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []

    # Accept both true JSON arrays and JSONL for easier dataset iteration.
    try:
        parsed = json.loads(text)
        if isinstance(parsed, list):
            return [row for row in parsed if isinstance(row, dict)]
        if isinstance(parsed, dict):
            if isinstance(parsed.get("items"), list):
                return [row for row in parsed["items"] if isinstance(row, dict)]
            raise ValueError("Unsupported eval set JSON object: expected key 'items' with a list")
    except json.JSONDecodeError:
        pass

    items: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip().rstrip(",")
            if not stripped or stripped in {"[", "]"}:
                continue
            items.append(json.loads(stripped))
    return items


def render_template(template: str, values: Dict[str, str]) -> str:
    rendered = template
    for key, value in values.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    return rendered


def strip_markdown_fence(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```[a-zA-Z]*", "", cleaned).strip()
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3].strip()
    return cleaned


def extract_json_payload(raw: str) -> Dict[str, Any]:
    cleaned = strip_markdown_fence(raw)

    try:
        payload = json.loads(cleaned)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not match:
            raise ValueError("No JSON object found in model output")
        payload = json.loads(match.group(0))

    if not isinstance(payload, dict):
        raise ValueError("Model output JSON must be an object")

    if "cypher" not in payload:
        raise ValueError("JSON missing required key: cypher")
    if not isinstance(payload["cypher"], str) or not payload["cypher"].strip():
        raise ValueError("cypher must be a non-empty string")

    params = payload.get("params", {})
    if params is None:
        params = {}
    if not isinstance(params, dict):
        raise ValueError("params must be an object")

    return {"cypher": payload["cypher"], "params": params}


def classify_error(error_message: str, from_format: bool = False) -> str:
    if from_format:
        return "format_error"

    lower = error_message.lower()
    if "invalid input" in lower or "syntax" in lower:
        return "syntax_error"
    if (
        "unknown label" in lower
        or "unknown relationship type" in lower
        or "unknown property" in lower
    ):
        return "schema_error"
    if "timeout" in lower or "timed out" in lower or "time out" in lower:
        return "timeout"
    return "execution_error"


def extract_result_ids(rows: List[Dict[str, Any]], k: int = 10) -> List[Any]:
    keys = (
        "jobId",
        "job_id",
        "candidateId",
        "candidate_id",
        "employerId",
        "employer_id",
        "itemId",
        "item_id",
        "id",
    )
    ids: List[Any] = []
    for row in rows:
        for key in keys:
            if key in row:
                ids.append(row[key])
                break
        if len(ids) >= k:
            break
    return ids


def _coerce_positive_int(value: Any, default: int = 10) -> int:
    try:
        candidate = int(value)
        return candidate if candidate > 0 else default
    except (TypeError, ValueError):
        return default


def build_client(model_name: str):
    normalized = model_name.strip().lower()
    if normalized == "gemini":
        return GeminiClient()
    if normalized == "mistral":
        return MistralClient()
    if normalized == "llama":
        return LlamaClient()
    if normalized == "qwen":
        return QwenClient()
    raise ValueError(f"Unsupported model name: {model_name}")


def append_jsonl(path: Path, payload: Dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False) + "\n")


def evaluate_case(
    model_name: str,
    client,
    neo4j_client: "Neo4jClient",
    test_case: Dict[str, Any],
    base_prompt_template: str,
    retry_prompt_template: str,
    schema_context: str,
    cypher_policy: str,
    max_attempts: int,
    timeout_ms: int,
) -> Dict[str, Any]:
    attempts: List[Dict[str, Any]] = []
    last_error = ""
    previous_query = ""
    final_status = "failed_after_3"
    result_count = 0
    result_ids: List[Any] = []

    task_context = json.dumps(test_case.get("context", {}), ensure_ascii=False, sort_keys=True)
    started = time.perf_counter()

    for attempt_no in range(1, max_attempts + 1):
        if attempt_no == 1:
            prompt = render_template(
                base_prompt_template,
                {
                    "SCHEMA_CONTEXT": schema_context,
                    "CYPHER_POLICY": cypher_policy,
                    "TASK_PROMPT": test_case["prompt"],
                    "TASK_CONTEXT_JSON": task_context,
                },
            )
        else:
            prompt = render_template(
                retry_prompt_template,
                {
                    "SCHEMA_CONTEXT": schema_context,
                    "CYPHER_POLICY": cypher_policy,
                    "TASK_PROMPT": test_case["prompt"],
                    "TASK_CONTEXT_JSON": task_context,
                    "PREVIOUS_QUERY": previous_query or "<none>",
                    "ERROR_MESSAGE": last_error or "<unknown>",
                },
            )

        llm_output_raw = ""
        llm_latency_ms = None
        cypher = None
        params: Dict[str, Any] | None = None
        db_latency_ms = None
        error = None
        error_type = None

        try:
            generation = client.generate(prompt)
            llm_output_raw = generation["text"]
            llm_latency_ms = generation["latency_ms"]

            parsed = extract_json_payload(llm_output_raw)
            cypher = parsed["cypher"]
            params = parsed["params"]

            execution = neo4j_client.execute(cypher=cypher, params=params, timeout_ms=timeout_ms)
            db_latency_ms = execution["latency_ms"]
            if execution["error"] is not None:
                error = execution["error"]
                error_type = classify_error(error)
            else:
                rows = execution["rows"]
                result_count = len(rows)
                k = _coerce_positive_int(test_case.get("context", {}).get("k"), default=10)
                result_ids = extract_result_ids(rows, k=max(1, k))
                final_status = "success"
        except Exception as exc:  # pragma: no cover - runtime integration errors are expected during eval.
            error = str(exc)
            if cypher is None:
                error_type = classify_error(error, from_format=True)
            else:
                error_type = classify_error(error)

        attempts.append(
            {
                "attempt_no": attempt_no,
                "llm_output_raw": llm_output_raw,
                "cypher": cypher,
                "params": params,
                "llm_latency_ms": llm_latency_ms,
                "db_latency_ms": db_latency_ms,
                "error_type": error_type,
                "error": error,
            }
        )

        if final_status == "success":
            break

        last_error = error or "Unknown error"
        previous_query = cypher or llm_output_raw

    end_to_end_ms = int((time.perf_counter() - started) * 1000)

    return {
        "model_name": model_name,
        "test_id": test_case["id"],
        "difficulty": test_case.get("difficulty"),
        "attempts": attempts,
        "final_status": final_status,
        "result_count": result_count,
        "result_ids": result_ids,
        "empty_result": final_status == "success" and result_count == 0,
        "end_to_end_ms": end_to_end_ms,
    }


def parse_model_names(value: str) -> List[str]:
    models = [part.strip().lower() for part in value.split(",") if part.strip()]
    if not models:
        raise ValueError("At least one model is required")
    return models


def main() -> None:
    parser = argparse.ArgumentParser(description="Run RedDot Cypher generation evaluations")
    parser.add_argument("--models", default="gemini", help="Comma-separated model names: gemini,mistral,llama,qwen")
    parser.add_argument("--eval-set", type=Path, default=Path("eval_set.jsonl"))
    parser.add_argument("--schema-context", type=Path, default=Path("schema_context.md"))
    parser.add_argument("--cypher-policy", type=Path, default=Path("cypher_policy.md"))
    parser.add_argument("--prompts-dir", type=Path, default=Path("prompts"))
    parser.add_argument("--run-root", type=Path, default=Path("runs"))
    parser.add_argument("--max-attempts", type=int, default=3)
    parser.add_argument("--timeout-ms", type=int, default=8000)
    parser.add_argument("--database", default=None, help="Optional Neo4j database override")
    args = parser.parse_args()

    try:
        from neo4j_client import Neo4jClient
    except ModuleNotFoundError as exc:
        if exc.name == "neo4j":
            raise SystemExit("Missing dependency: neo4j. Install requirements before running eval.") from exc
        raise

    project_root = Path(__file__).resolve().parents[1]
    eval_set_path = (project_root / args.eval_set).resolve()
    schema_path = (project_root / args.schema_context).resolve()
    policy_path = (project_root / args.cypher_policy).resolve()
    prompts_dir = (project_root / args.prompts_dir).resolve()
    run_root = (project_root / args.run_root).resolve()

    schema_context = load_text(schema_path)
    cypher_policy = load_text(policy_path)
    base_prompt_template = load_text(prompts_dir / "base_prompt.txt")
    retry_prompt_template = load_text(prompts_dir / "retry_prompt.txt")
    eval_set = load_eval_set(eval_set_path)

    model_names = parse_model_names(args.models)

    run_dir = run_root / datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    run_dir.mkdir(parents=True, exist_ok=False)
    results_path = run_dir / "results.jsonl"

    all_records: List[Dict[str, Any]] = []

    with Neo4jClient.from_env(database=args.database) as neo4j_client:
        for model_name in model_names:
            client = build_client(model_name)
            for test_case in eval_set:
                record = evaluate_case(
                    model_name=model_name,
                    client=client,
                    neo4j_client=neo4j_client,
                    test_case=test_case,
                    base_prompt_template=base_prompt_template,
                    retry_prompt_template=retry_prompt_template,
                    schema_context=schema_context,
                    cypher_policy=cypher_policy,
                    max_attempts=args.max_attempts,
                    timeout_ms=args.timeout_ms,
                )
                append_jsonl(results_path, record)
                all_records.append(record)

    summary = summarize_results(all_records, max_attempts=args.max_attempts)
    summary["config"] = {
        "models": model_names,
        "eval_set": str(eval_set_path),
        "schema_context": str(schema_path),
        "cypher_policy": str(policy_path),
        "max_attempts": args.max_attempts,
        "timeout_ms": args.timeout_ms,
    }

    summary_path = run_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print(f"Run complete: {run_dir}")
    print(f"Results: {results_path}")
    print(f"Summary: {summary_path}")


if __name__ == "__main__":
    main()
