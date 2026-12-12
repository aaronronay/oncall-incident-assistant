# Incident agent (week 3)

Planned: an agent on the Claude Agents SDK that runs when an alert fires.

**Read-only tools (v1):**
- `query_prometheus(promql)`: current and recent metric values
- `read_recent_logs(minutes)`: API log lines around the alert
- `list_recent_deploys()`: what changed and when

**Output:** an incident summary with impact, timeline, likely cause, evidence (the exact
queries and log lines it used) and one suggested next step.

**Guardrails:** no write tools; a human approves every action; the summary must cite
evidence for every claim; "unknown" is an allowed answer.
