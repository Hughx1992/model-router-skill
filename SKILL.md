---
name: model-router
description: Route each user request to the most cost-effective model tier (local Ollama, mid cloud, strong cloud) based on task complexity, code intent, and risk signals. Use when building or operating multi-model OpenClaw workflows, reducing inference cost, adding fallback chains, or selecting provider/model dynamically per request.
---

# Model Router Skill

Route each request by complexity first, then by cost.

## Inputs

- Read the user request text.
- Optionally read short execution context (task source, previous failure, timeout, risk flag).

## Routing Contract

- Run `scripts/router.py` with the request text.
- Parse JSON output.
- Use `route` as the primary selector.
- Resolve `route` to provider/model via host config (do not hardcode provider credentials in this skill).

## Default Tiering

- `local_fast`: local Ollama model for simple summarization, rewriting, extraction, classification, and routine tasks.
- `cloud_mid`: cloud mid-tier model for regular coding and medium analysis.
- `cloud_strong`: cloud high-tier model for complex reasoning, architecture tradeoffs, and critical debugging.

## Upgrade Rules

- Upgrade to `cloud_mid` when code/debug/build API intent appears.
- Upgrade to `cloud_strong` when architecture, multi-step planning, or high-risk language appears.
- Keep local routing only when confidence is high and no complexity signals are present.

## Fallback Rules

- Use the fallback chain in output order.
- If `local_fast` fails, timeout occurs, or output quality is insufficient, move to `cloud_mid`.
- If `cloud_mid` fails or rate limits, move to `cloud_alt_mid`.
- If `cloud_strong` fails, fall back to `cloud_mid`.

## Logging

- Log `task_type`, `route`, `confidence`, `reason`, and whether fallback was used.
- Keep logs compact and machine-readable.

## Calibration Loop

- Review routing logs regularly.
- Add or refine keyword rules for false positives and false negatives.
- Preserve conservative escalation for high-impact production tasks.
