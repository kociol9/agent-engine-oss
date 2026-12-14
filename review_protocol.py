"""Versioned bounded repository review protocol; no external actions."""
import json
PREFIX="Repo review loop v1 (max 2 revisions). "
CODE_PREFIX="Code review loop v1 (max 2 revisions). "
MAX_TURNS=8
MAX_ATTEMPTS=3
def code_enabled(goal): return goal.startswith(CODE_PREFIX)
def enabled(goal): return goal.startswith(PREFIX) or code_enabled(goal)
def review(text):
    if type(text) is not str:
        return None
    try:
        x = text.strip()
        if x.startswith("```json\n") and x.endswith("```"):
            x = x[8:-3].strip()
        r = json.loads(
            x,
            object_pairs_hook=lambda pairs: dict(pairs)
            if len(pairs) == len(dict(pairs))
            else (_ for _ in ()).throw(ValueError("Duplicate key")),
        )
        if not isinstance(r, dict) or set(r) != {"decision", "reason"} or r["decision"] not in ("approve", "reject"):
            return None
        reason = r["reason"]
        if not isinstance(reason, str) or not reason or reason != reason.strip() or len(reason) > 200 or not all(ch.isprintable() for ch in reason):
            return None
        return r
    except (ValueError, TypeError, AttributeError):
        return None
def next_role(prior):
    n = len(prior)
    if n == 0:
        return "planner"
    if n >= MAX_TURNS:
        return None

    expected = "planner"
    attempts = 0
    for entry in prior:
        if expected is None:
            return None
        try:
            if entry["role"] != expected:
                return None
            if expected == "reviewer":
                decision = review(entry["text"])
        except (KeyError, TypeError, IndexError):
            return None

        if expected == "planner":
            expected = "developer"
        elif expected == "developer":
            expected = "reviewer"
        elif expected == "reviewer":
            attempts += 1
            if decision is None:
                return None
            if decision["decision"] == "approve":
                expected = "tester"
            elif attempts < MAX_ATTEMPTS:
                expected = "developer"
            else:
                expected = None
        else:
            expected = None
    return expected
def completed_roles(texts):
    prior=[]
    for text in texts:
        role=next_role(prior)
        if role is None: raise ValueError("Unexpected review-loop stage")
        prior.append({"role":role,"text":text})
    return prior
