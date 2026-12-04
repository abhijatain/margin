# 0006 Data versioning and lineage

Status: Accepted
Date: 2026-12-04

## Context

Owners act on Margin's numbers and recommendations and spend money on them. When a result looks wrong, or new data arrives, we must be able to answer:

- **Backward:** which data, code version, analysis and AI step produced this recommendation?
- **Forward:** an upload had an error; which results, diagnoses, tasks and test verdicts used it?

Data keeps changing: owners re-upload overlapping exports, correct mistakes and add new weeks. Analyses, prompts and models change with each release. Without versioning, yesterday's result can't be explained or reproduced today. ML tools like MLflow solve this for experiments (run → data → model → metrics), but our chain continues into business decisions: diagnosis → tasks → tests → outcomes.

## Decision

- **Append-only data.** Uploaded sources are immutable and keep their original file and checksum. Canonical records are never updated or deleted in place: corrections insert a new row and mark the old one `replaced_by`.
- **Data versions.** After each processed source or correction, a data version is recorded per business and category, identified by a hash of the active record IDs.
- **Runs record everything needed to reproduce them:** analysis name and version, parameters, data version, input hash and the git commit of the running code. Model runs add a model card. AI steps record prompt version, model name, inputs and outputs.
- **One lineage table** (`lineage_links`) holds typed edges between any two items (`produced`, `used_by`, `evidence_for`, `addressed_by`, `tested_by`, `replaced_by`). Every edge points the way information flows, from the thing used to the thing made from it, so walking backwards always means "where did this come from" and forwards "what did this affect". Edges are written in the same transaction as the item, through one helper in `core.lineage`. Links are never edited.
- **Owners can see lineage:** tap a number to see its source, and a "How we got here" timeline per problem.
- **Deletion wins over lineage:** deleting a business or a customer's records removes personal data; links keep a "deleted" marker so the chain stays readable.
- **No MLflow in the product.** Lineage lives in Postgres with the business's data. MLflow may be used by developers for offline model comparison on synthetic data only.

## Consequences

- Any result can be explained and re-run on the same data, and compared with a run on newer data.
- An error in an upload can be traced to everything it affected, which is then marked "Needs re-checking".
- Storage grows because old record versions are kept. Acceptable at small-business data sizes; old versions can be compacted after a retention period if needed.
- Every module that creates runs or decisions must also write lineage links. Integration tests check this, and a database trigger blocks in-place updates of append-only tables.
- Queries for "current" data must filter out replaced records. Repositories provide this by default, so business code doesn't repeat it.

## Alternatives considered

- **Edit records in place, keep an audit log:** simpler queries, but results can't be reproduced against the data they actually used, and forward impact is hard to compute.
- **MLflow or OpenLineage as the lineage store:** good for ML experiments and data pipelines, but they don't model business decisions, don't separate data by business, and add another server to run and secure.
- **Event sourcing for everything:** full history by design, but much more complex to build and query than this project needs.
