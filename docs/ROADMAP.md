# Roadmap

## Week 1: app and monitoring
- [x] Orders API with Prometheus metrics
- [x] Alert rules: service down, high error rate, high p95 latency
- [x] Grafana dashboard (golden signals)
- [x] Tests
- [ ] Install Docker Desktop and run the full stack
- [ ] Watch each alert fire in Prometheus at least once

## Week 2: failure scenarios and runbooks
- [x] Fault injection: latency, errors, database loss
- [ ] Add a "bad deploy" scenario (new version with a bug, then roll back)
- [ ] Add a disk-pressure or memory-pressure scenario
- [ ] One runbook per alert in `runbooks/`
- [ ] First blameless postmortem in `postmortems/`

## Week 3: incident agent
- [ ] Agent on the Claude Agents SDK with read-only tools:
      `query_prometheus`, `read_recent_logs`, `list_recent_deploys`
- [ ] Output: incident summary (impact, timeline, likely cause, evidence, next step)
- [ ] Human approval before any action; no write tools in v1
- [ ] Evaluation script: run every scenario, score whether the agent named the right cause

## Week 4: pipeline and infrastructure as code
- [ ] GitHub Actions: lint, tests, `terraform fmt` / `validate` / `plan`
- [ ] GitHub OIDC to AWS, no stored keys, least-privilege role
- [ ] Terraform: S3 bucket for incident reports (us-east-2), destroy after demo
- [ ] Short demo GIF in the README
