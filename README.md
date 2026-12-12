# On-Call Incident Assistant

A hands-on reliability lab: a small service that is monitored, broken on purpose,
and investigated by an AI agent that drafts the incident summary for a human to approve.

> **Status:** lab / reference project, not a production system. Built to practice and
> demonstrate incident response, observability, infrastructure-as-code and safe use of AI
> in operations.

## What it does

1. **Orders API** (`app/`): a small Python (FastAPI + SQLite) service that exposes
   Prometheus metrics at `/metrics`.
2. **Monitoring** (`monitoring/`): Prometheus scrapes the service, alert rules fire on
   availability, error rate and latency, and a Grafana dashboard shows the four golden signals.
3. **Failure injection** (`chaos/`): a script that causes real failures (added latency,
   errors, a broken database connection) so the alerts fire for real reasons.
4. **Incident agent** (`agent/`, *planned*): when an alert fires, the agent gathers metrics,
   logs and recent changes, then writes an incident summary with impact, likely cause,
   evidence and a suggested next step. **It is read-only. A human approves every action.**
5. **Runbooks and postmortems** (`runbooks/`, `postmortems/`): one per failure scenario.
6. **Pipeline and IaC** (`infra/`, *planned*): Terraform deployed through GitHub Actions,
   using OIDC (no stored AWS keys) and least-privilege IAM roles.

## Architecture

```
            +-------------+     scrape /metrics     +-------------+
 client --> |  Orders API | <---------------------- | Prometheus  | --> alert rules
            |  (FastAPI)  |                         +-------------+
            +------+------+                                |
                   |                                       v
               SQLite DB                         +-------------------+
                   ^                             | Incident agent    |  (planned)
                   |  inject faults              | read-only tools:  |
            +------+------+                      | metrics, logs,    |
            |  chaos/     |                      | recent deploys    |
            +-------------+                      +---------+---------+
                                                           |
                                      Grafana              v
                                    dashboards      incident summary --> human approves
```

## Run it locally (no Docker needed)

Requires Python 3.11+.

```bash
make setup     # create .venv and install dependencies
make run       # start the API on http://localhost:8000
make test      # run the tests
```

Then try:

```bash
curl -s localhost:8000/health
curl -s -X POST localhost:8000/orders -H 'content-type: application/json' -d '{"item":"widget","quantity":2}'
curl -s localhost:8000/metrics | grep orders_
```

## Run the full stack (Docker)

With Docker Desktop installed:

```bash
docker compose up --build
```

- API: http://localhost:8000
- Prometheus: http://localhost:9090 (see **Alerts**)
- Grafana: http://localhost:3000 (anonymous viewer access; dashboard "Orders API")

## Break it on purpose

```bash
make chaos-latency   # add 1.5 s latency to every request
make chaos-errors    # make 30% of requests return 500
make chaos-db        # simulate a lost database connection
make chaos-clear     # back to normal
make load            # send steady traffic so the alerts have data
```

The fault endpoint only exists when `CHAOS_ENABLED=true`, which is the local default.

## Design choices

- **Golden signals first.** Latency, traffic, errors and saturation drive every alert.
- **Alerts on symptoms, not causes.** Users feel errors and slowness; the agent and the
  runbooks work back to the cause.
- **The agent never acts alone.** Read-only tools, an evidence-based summary, and a human
  decision. This is how AI should enter an on-call rotation at a regulated company.
- **Every scenario has a runbook and a postmortem.** The write-ups matter as much as the code.

## Roadmap

See [docs/ROADMAP.md](docs/ROADMAP.md).
