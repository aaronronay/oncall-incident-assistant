# Runbook: OrdersApiHighErrorRate

**Alert:** more than 5% of requests return 5xx for 1 minute.
**User impact:** customers see failed order submissions or order lists.

## Triage (first 5 minutes)
1. Confirm the impact on the Grafana "Orders API" dashboard: error rate and traffic panels.
2. Which routes are failing? `sum by (route, status) (rate(orders_http_requests_total{status=~"5.."}[1m]))`
3. Did anything change? Check `orders_build_info` for a new version and any recent deploys.
4. Is the database involved? Check `OrdersApiDatabaseErrors` and `increase(orders_db_errors_total[5m])`.
5. Read the API logs for `request failed` and `failed:` lines.

## Mitigation
- Recent deploy is the cause: roll back to the previous version.
- Database errors: follow `database-unavailable.md`.
- Injected fault in the lab: `make chaos-clear`.

## Communicate
Post status at start, every 15 minutes, and at resolution: impact, what we know, next update time.

## After
Write a blameless postmortem in `postmortems/` within 2 business days.
