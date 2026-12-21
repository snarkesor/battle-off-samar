# AGENTS.md — Project Samar

Instructions for all AI coding agents working in this repository.

---

## Read This First

This is a historical research system. The subject is the Battle off Samar, October 25, 1944. The database contains primary historical evidence. Errors introduced here cannot be undone by re-running a script — they corrupt the historical record.

**Historical evidence first. Reconstruction second. Visualization third. Cinema last.**

---

## Mandatory Rules

### Historical data

- **Never modify or delete rows in `observations`, `sources`, or `documents` tables.**
- **Never infer or fabricate historical values** (positions, times, bearings, speeds, ranges, vessel names, formation assignments). If a value is missing, leave the field null.
- All changes to historical evidence go through the human review workflow with status `pending` → `under review` → `approved`.
- Navigational states are derived. Never treat them as primary sources.

### Code quality

- All work goes on a feature branch. Never push directly to `main`.
- Run `pytest` before marking work complete. All tests must pass.
- Write a test for every new function that touches the database or reconstruction logic.
- Document architectural decisions in `docs/adr/` using the ADR template.
- Configuration comes from environment variables. No hardcoded credentials, API keys, or connection strings.

### Database

- Never run destructive migrations (`DROP TABLE`, `DROP COLUMN`, `TRUNCATE`) without an explicit instruction and a confirmed backup.
- All schema changes go through Alembic migrations. Never alter the schema directly.
- Preserve original field values alongside any normalized or converted values.

### AI and document extraction

- AI-extracted observations start with status `pending`. They are never `approved` without human review.
- Every extracted observation must include a verbatim source quotation and an exact page or section reference.
- Confidence scores are estimates, not authorities.
- Never send production data or primary source documents to an external model without approval.

### Spending

- Do not change API spending limits, purchase credits, or enable auto-reload.
- Record estimated token and cost usage for each AI API call in task logs.
- Use the cheapest model that can do the job correctly.

---

## Repository Structure

```
docs/           Architecture, ADRs, research protocols, extraction schemas
src/samar/
  db/           SQLAlchemy models, database connection
  ingestion/    Document storage interface, OCR, extraction workflows
  reconstruction/ Navigational reconstruction engine
  api/          Internal data access layer
  app/          Streamlit application
migrations/     Alembic migration files
tests/          pytest tests
scripts/        One-off utilities (never run against production without approval)
prompts/        AI extraction and analysis prompt templates
```

---

## Development Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env   # then fill in DATABASE_URL
alembic upgrade head
pytest
```

---

## Branches and PRs

- Branch naming: `feature/<short-description>`, `fix/<short-description>`, `docs/<short-description>`
- PR title format: `[Milestone N] Short description`
- Every PR must include: what changed, why, and what tests cover it.

---

## When in Doubt

Stop. Do not guess at a historical value. Do not modify evidence tables. Open an issue or ask the project owner.

<!-- BEGIN AWS Agent Toolkit rules -->
# AWS Guidance for the new AWS experience

This user has signed up for the new AWS experience. This experience lets you sign into AWS using a social provider and requires the following additional context.

Where this guidance conflicts with the project's own instructions, the project's instructions take precedence.

## Context

### Terminology:

- Say "project" instead of "account" — a project contains an AWS account and settings for sharing with other collaborators
- Say "team member" instead of "IAM user" — users are invited by email, not created or federated in IAM
- Say "AWS Settings" when referring to management tasks at settings.aws.com (project management, billing, team members, spend limits)
- Say "selected Region" when referring to the user's Region — not "home Region"
- The user has a managed IAM experience with managed SCPs and RCPs

### Constraints:

- All projects share a single AWS Region (us-east-2). Resources cannot be created in other Regions.
- MUST create all Regional resources in us-east-2
- MUST NOT use Lambda@Edge, CloudFormation StackSets, cross-Region replication, or Route 53 cross-Region routing
- CloudFront actions ARE allowed in us-east-1 as it is a global service
- IAM permissions for human access are managed by AWS
- For any AWS task, first call aws___search_documentation with topic agent_skills and load the matching skill with aws___retrieve_skill
<!-- END AWS Agent Toolkit rules -->
