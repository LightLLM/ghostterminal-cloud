---
inclusion: always
---

# GhostTerminal — Technology Stack

## Backend
- Python 3.11+
- FastAPI 0.115 with Pydantic v2
- pydantic-settings for configuration
- SQLite (aiosqlite) for optional persistence
- Hypothesis 6.x for property-based testing
- Pytest 8.x with pytest-asyncio

## Frontend
- React 18 with TypeScript (strict mode)
- Vite 5 build tool
- No CSS framework — custom inline styles matching the design system
- xterm.js for terminal rendering (optional enhancement)

## Design Tokens (always use these variables)
- `--obsidian: #080B12` — primary background
- `--terminal-green: #4ADE80` — legacy/success
- `--spectral-violet: #8B5CF6` — Kiro/rules
- `--modern-cyan: #38BDF8` — modern engine
- `--warning-amber: #FBBF24` — mutations/warnings
- `--failure-red: #FB7185` — errors/divergence
- `--text-primary: #F1F5F9`

## Conventions
- Backend: snake_case, type annotations everywhere, no Any
- Frontend: PascalCase components, camelCase functions, strict TS
- API responses: always structured JSON, never raw strings
- Tests: pytest for backend, no test weakening allowed
- All mutation IDs must be in the allowlist — no arbitrary code execution

## File locations
- Legacy engine: `backend/app/legacy/engine.py` (frozen — do not modify to hide bugs)
- Modern engine: `backend/app/modern/engine.py`
- Verification: `backend/app/verification/`
- Fixtures: `backend/fixtures/`
- Frontend: `frontend/src/`
