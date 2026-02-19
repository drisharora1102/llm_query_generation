# Cypher Evaluation Policy (Candidate-Job KG)

## Mandatory Rules

1. Read-only queries only.
- Disallowed keywords: `CREATE`, `MERGE`, `DELETE`, `DETACH`, `SET`, `REMOVE`, `DROP`, `CALL dbms`, `CALL apoc.periodic`.

2. Query must be bounded.
- If `k` is provided in task context, use `LIMIT $k`.
- If `k` is not provided, use a safe fixed limit where appropriate (for example `LIMIT 25`).

3. Use only known schema terms.
- Allowed labels and relations must come from `schema_context.md`.
- Do not invent properties, labels, or relationship types.

4. Parameterize runtime values.
- Use parameters for dynamic values (`$candidateId`, `$jobId`, `$city`, `$k`, etc.).
- Avoid hardcoded ids unless explicitly required by the task.

5. Deterministic ordering.
- For ranked outputs, include `ORDER BY` before `LIMIT`.
- Add tie-breakers when possible (for example `job.job_id ASC`).

6. Avoid expensive unconstrained scans.
- Anchor `MATCH` using ids/filters from context.
- Avoid disconnected patterns that cause cartesian products.

7. Return stable aliases.
- For recommendation-style job outputs, prefer:
```cypher
RETURN job.job_id AS jobId, score AS score, reason AS reason
```
- For non-recommendation analytics, return clear aliased columns (for example `candidateId`, `jobId`, `employerId`, `count`).

8. Output contract.
- Output executable Cypher only inside the JSON `cypher` field.
- No markdown, prose, or comments inside `cypher`.

## Reference Query Pattern

```cypher
MATCH (c:Candidate {candidate_id: $candidateId})-[:HAS_SKILL]->(s:Skill)<-[:REQUIRES]-(job:Job)
WHERE NOT (c)-[:APPLIED_TO]->(job)
WITH job, count(DISTINCT s) AS score
RETURN job.job_id AS jobId, score AS score, "shared_skills" AS reason
ORDER BY score DESC, jobId ASC
LIMIT $k
```
