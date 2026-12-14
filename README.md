# Agent Engine OSS

A small, dependency-free Python library for deterministic control policies in AI-assisted software development. This is an extracted subset of an existing Agent Engine, not a complete autonomous coding agent.

## Features

- Failure classification, bounded retry budgets and escalation on repeated code defects.
- Strict JSON review parsing and bounded planner/developer/reviewer/tester sequencing.
- Fail-closed provider selection using explicitly supplied probe functions.

The library does not launch agents, execute model-generated code, make network calls, deploy software or use API credentials. Real model adapters and infrastructure integration are outside this release.

## Quick start

Python 3.10 or later; no third-party packages required.

```bash
python -m unittest discover -v
```

```python
from failure_policy import route
from review_protocol import next_role, review
from provider_router import select

result = route(
    {"code": "TEST_DEFECT", "detail": "Assertion failed", "known": True},
    {"code": 0, "test": 0, "infra": 0},
    {"code": 2, "test": 2, "infra": 1},
)
assert result["action"] == "REGEN_TESTS"

assert next_role([]) == "planner"
assert review('{"decision":"approve","reason":"Tests pass"}')["decision"] == "approve"

# Synthetic probe, not a live AI connection:
assert select(
    [("example", "enabled")],
    {"example": lambda: {"state": "ready"}},
)["state"] == "ready"
```

## Modules

| Module | Responsibility |
| --- | --- |
| failure_policy.py | Classify trusted failure signals and enforce retry budgets |
| review_protocol.py | Validate reviewer output and determine the next role |
| provider_router.py | Select an eligible provider or stop on uncertainty |

## Security boundary

Callers are responsible for authenticating failure signals, provider probes and review provenance. A valid review message alone does not establish that a real reviewer approved a change. These helpers are policy primitives, not a sandbox or authorization system.

## Status

Initial extracted library. No claim of production readiness or real-provider integration. Tests run locally without paid services. Contributions and reproducible bug reports are welcome after publication.

## License

MIT (see LICENSE).
