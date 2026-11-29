---
inclusion: fileMatch
fileMatchPattern: ["**/*.py", "**/*.ts", "**/*.tsx"]
---

# GhostTerminal — Coding Standards

## Python
- Python 3.11+ type annotations on all public functions
- Pydantic v2 models for all API request/response shapes
- No `Any` type except where unavoidable (document why)
- Dataclasses for internal domain models (LegacyItem, BusinessRule, etc.)
- f-strings for string formatting
- `snake_case` for functions and variables, `PascalCase` for classes
- Maximum function length: 60 lines (split if longer)
- Error handling: always catch specific exceptions, never bare `except:`

## TypeScript / React
- Strict TypeScript — no `any`, no `@ts-ignore`
- Functional components only (no class components)
- Props interfaces defined above each component
- `camelCase` for functions/variables, `PascalCase` for components/types
- Inline styles using CSS custom properties from the design system
- No external CSS frameworks
- `aria-label` on all interactive elements without visible text labels
- `aria-current="page"` on active navigation items

## Security
- Validate all mutation IDs against the allowlist before execution
- No `eval()`, `exec()`, or dynamic code execution
- No arbitrary filesystem access beyond `settings.fixtures_path`
- Never log credentials or secrets
- Sanitize all user input at the API boundary (Pydantic handles this)

## Testing
- Each business rule has at least one test
- Tests must assert on actual behavior, not implementation details
- Never remove assertions to make a test pass
- Use `pytest.mark.parametrize` for boundary conditions
- Property-based tests use `@settings(max_examples=100)` minimum
