# RedDot Cypher Query Generation Evaluation Report

Date: 2026-02-19
Run ID: `<fill from runs/<timestamp>>`

## 1. Model Setup

- Models evaluated:
  - Gemini (`<model id>`)
  - Mistral-7B-Instruct (`<endpoint/model id>`)
  - Llama 3.1 8B Instruct (`<endpoint/model id>`)
  - Qwen2.5 7B Instruct (`<endpoint/model id>`)
- Neo4j snapshot date/version: `<fill>`
- Domain: Candidate-Job knowledge graph (`Candidate`, `Job`, `Employer`, `Skill`)
- Timeout settings:
  - DB timeout: `<fill ms>`
  - Max attempts per test: `3`

## 2. Dataset

- Total test cases: `<fill>`
- Difficulty distribution:
  - Easy: `<fill>`
  - Medium: `<fill>`
  - Hard: `<fill>`

## 3. Prompt and Retry Policy

- Base prompt: `prompts/base_prompt.txt`
- Retry prompt: `prompts/retry_prompt.txt`
- Retry strategy:
  - Attempt 1: base prompt
  - Attempt 2-3: retry prompt with previous query + Neo4j error + schema reminder

## 4. Reliability Metrics

| Model | Success@1 | Success@<=3 | Failed-after-3 | Avg retries |
|---|---:|---:|---:|---:|
| Gemini | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Mistral | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Llama | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Qwen | `<fill>` | `<fill>` | `<fill>` | `<fill>` |

## 5. Latency Metrics (ms)

| Model | LLM p50 | LLM p95 | DB p50 | DB p95 | E2E p50 | E2E p95 |
|---|---:|---:|---:|---:|---:|---:|
| Gemini | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Mistral | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Llama | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` |
| Qwen | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` | `<fill>` |

## 6. Failure Type Breakdown

Include bar/pie plots or table from `summary.json`:

- `syntax_error`
- `schema_error`
- `timeout`
- `format_error`
- `execution_error`

## 7. Qualitative Examples

Add 5-10 examples with:

- Test ID
- Model
- Failed query snippet (or successful fixed retry)
- Error type
- Why retry succeeded/failed
- Include both recommendation tasks and non-recommendation analytical tasks

## 8. Conclusions

- Best model by reliability: `<fill>`
- Best model by latency: `<fill>`
- Tradeoff summary: `<fill>`
- Recommendation for deployment: `<fill>`

## 9. Reproducibility

- Command used:

```bash
python runner/run_eval.py --models gemini,mistral,llama,qwen --max-attempts 3 --timeout-ms 8000
```

- Raw run data:
  - `runs/<timestamp>/results.jsonl`
  - `runs/<timestamp>/summary.json`
