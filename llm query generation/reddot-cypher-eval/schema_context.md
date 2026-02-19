# Knowledge Graph Schema 
This is a starter schema context for the Cypher-generation evaluation harness. Replace this with an exact schema snapshot from your Neo4j instance before final benchmarking.

## Node Labels

### `Candidate`

* `candidate_id` (string, unique)
* `visa_class` (string)
* `country_code` (string)
* `postal_code` (string)
* `highest_education` (string, nullable)
* `travel_willingness` (string)
* `skill_set` (string)
* `positions_held_count` (integer)
* `work_authorization` (string)
* `currently_employed_flag` (integer)
* `years_experience_total` (integer)
* `relocation_willing` (string)
* `home_city` (string)
* `home_state` (string)
* `dataset_split` (string)
* `primary_language` (string)
* `desired_titles` (string)
* `profile_window` (integer)
* `field_of_study` (string)
* `management_experience_flag` (integer)
* `direct_reports_count` (integer)
* `current_or_recent_title` (string)
* `graduation_date` (date)

### `Employer`

* `employer_id` (string, unique)
* `employer_name` (string)
* `employer_type` (string)
* `hq_city` (string)
* `hq_state` (string)
* `size_band` (string)

### `Job`

* `job_id` (string, unique)
* `sector` (string)
* `labor_professional_flag` (string)
* `posting_window` (integer)
* `work_city` (string)
* `work_state` (string)
* `country_code` (string)
* `postal_code` (string)
* `post_start_date` (date)
* `post_end_date` (date)
* `occupation_title` (string)
* `work_arrangement` (string)
* `employment_type` (string)
* `min_education_level` (string, nullable)
* `min_experience_years` (integer)
* `experience_band` (string)
* `required_skills` (string)
* `hourly_pay_usd` (float)
* `openings_count` (integer)
* `visa_sponsorship_available` (string)
* `job_summary` (string)
* `eligibility_rule` (string)
* `benefits_offered` (string)
* `requirements_summary` (string)

### `Skill`

* `name` (string, unique)

## Relationships

* `(:Candidate)-[:APPLIED_TO {application_id, applied_timestamp, decision_timestamp, apply_channel, application_outcome, skill_match_score, skill_overlap_count, interaction_strength, hourly_pay_expected_usd, meets_experience, meets_education, role_visa_compatible, sponsorship_requested, sponsorship_feasible}]->(:Job)`
* `(:Candidate)-[:HAS_SKILL]->(:Skill)`
* `(:Job)-[:REQUIRES]->(:Skill)`
* `(:Candidate)-[:RECOMMENDED {score, generated_at}]->(:Job)`

## Optional Constraints / Indexes

### Constraints (uniqueness)

* `CONSTRAINT candidate_id_unique FOR (c:Candidate) REQUIRE c.candidate_id IS UNIQUE`
* `CONSTRAINT employer_id_unique FOR (e:Employer) REQUIRE e.employer_id IS UNIQUE`
* `CONSTRAINT job_id_unique FOR (j:Job) REQUIRE j.job_id IS UNIQUE`
* `CONSTRAINT skill_name_unique FOR (s:Skill) REQUIRE s.name IS UNIQUE`

### Indexes

* `INDEX cand_visa_idx FOR (c:Candidate) ON (c.visa_class)`
* `INDEX job_flag_idx FOR (j:Job) ON (j.labor_professional_flag)`
* `INDEX job_sector_idx FOR (j:Job) ON (j.sector)`

## Canonical Recommendation Output Contract

For recommendation requests, prefer this return shape:

```cypher
RETURN job.job_id AS jobId, score AS score, reason AS reason
```

* `jobId`: stable job identifier
* `score`: numeric ranking score (higher is better)
* `reason`: short textual or symbolic explanation (optional but encouraged)

## Runtime Parameters

Typical parameters:

* `candidate_id` (string)
* `job_id` (string)
* `k` (integer)
* optional filters: `sector`, `labor_professional_flag`, `work_city`, `work_state`, `work_arrangement`, `employment_type`, `visa_sponsorship_available`, `min_hourly_pay_usd`, `max_hourly_pay_usd`, `excludedJobIds`, `excludedEmployerIds`

## Notes

* Your graph includes both denormalized skill text (`Candidate.skill_set`, `Job.required_skills`) and normalized skill nodes via `(:Candidate)-[:HAS_SKILL]->(:Skill)` and `(:Job)-[:REQUIRES]->(:Skill)`. For benchmarking Cypher generation, prefer the normalized graph relationships where possible.
* Keep this file synchronized with a frozen KG snapshot for fair model comparisons.
* If the production schema differs, update labels/relationships/properties here before running evaluations.
