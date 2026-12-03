# GhostTerminal Security

## Threat Model

GhostTerminal is a public demo application for a hackathon. It processes only synthetic industrial inventory data. The realistic threats are: abuse of compute (resource exhaustion), injection via mutation endpoints, and cross-session interference in a multi-user deployment.

## Controls Implemented

### Input Validation
- All API request bodies are validated by Pydantic models at the boundary (typed fields, `gt=0` quantity constraints, length limits)
- Mutation IDs are validated against a fixed allowlist (M001–M007); anything else is rejected with HTTP 400
- No endpoint accepts or executes arbitrary code, templates, or programs

### No Dangerous Capabilities
- No `eval()`, `exec()`, or dynamic code execution anywhere in the codebase
- No arbitrary filesystem access — the backend reads only from `settings.fixtures_path`
- No real industrial control connections — the legacy system is a simulation
- No credentials or secrets in code or logs

### Resource Limits
- `max_scenario_operations: 500` — bounded scenario sizes
- `verification_timeout_seconds: 60`
- `hypothesis_max_examples: 100`
- Transaction history queries capped at 1000

### State Isolation
- Verification scenarios create fresh, independent engine instances per run — a mutated engine state cannot leak into another scenario
- Interactive engines and the active-mutation set are per visitor session (`X-Session-Id`, validated against `^[A-Za-z0-9_-]{8,64}$`; anything else falls back to the default session). The mutation set is bound through a `ContextVar`, so one visitor's mutation can never change another visitor's execution. Sessions are capped at 500 (LRU)

### CORS
- Currently permissive (`*`) for the demo. For public deployment, restrict `allow_origins` to the frontend host.

## Known Limitations

1. **Session ids are not authentication:** a session id is an isolation key, not a secret credential. Anyone who obtains a tab's id could drive that session (there is no private data in it).
2. **CORS permissive:** tighten before public deployment.
3. **No rate limiting:** a public deployment should add request rate limits.

## Recommendations for Public Deployment

- Restrict CORS to the deployed frontend origin
- Add rate limiting (e.g. per-IP request caps)
- Run behind a reverse proxy with TLS
- Disable any development-only endpoints (none currently exist beyond the standard API)
