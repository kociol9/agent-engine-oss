"""Fail-closed provider selection. No network, credentials or automatic retries."""
# Only tested and authorized real adapters belong in the runtime registry.
# These names describe policy; disabled entries are not callable.
POLICY=(
    ("codex-chatgpt","enabled"),
    ("claude-subscription","manual_only"),
    ("gemini-antigravity","manual_only"),
    ("gemini-api-free","unverified"),
    ("local-model","unverified"),
)
def select(policy, probes):
    """Validate the full policy before probing any adapter."""
    try:
        entries = iter(policy)
    except TypeError as exc:
        raise ValueError("Invalid provider policy") from exc

    validated = []
    names = set()
    for entry in entries:
        if isinstance(entry, (str, bytes, dict)):
            raise ValueError("Invalid provider policy entry")
        try:
            name, state = entry
        except (TypeError, ValueError) as exc:
            raise ValueError("Invalid provider policy entry") from exc
        if not isinstance(name, str) or not name.strip():
            raise ValueError("Invalid provider name")
        if name in names:
            raise ValueError("Duplicate provider")
        names.add(name)
        validated.append((name, state))

    allowed_states = ("enabled", "manual_only", "unverified", "disabled")
    if any(not isinstance(state, str) or state not in allowed_states
           for _, state in validated):
        raise ValueError("Unknown provider policy")

    enabled = False
    for name, state in validated:
        if state != "enabled":
            continue
        enabled = True
        if name not in probes:
            return {"state": "blocked", "reason": "ADAPTER_UNAVAILABLE", "provider": name}
        probe = probes[name]
        if not callable(probe):
            return {"state": "blocked", "reason": "ADAPTER_UNAVAILABLE", "provider": name}
        try:
            result = probe()
        except Exception:
            return {"state": "blocked", "reason": "UNKNOWN_PROVIDER_STATE", "provider": name}
        if not isinstance(result, dict) or set(result) != {"state"}:
            return {"state": "blocked", "reason": "UNKNOWN_PROVIDER_STATE", "provider": name}
        if result["state"] == "ready":
            return {"state": "ready", "provider": name}
        if result["state"] == "limit":
            continue
        return {"state": "blocked", "reason": "PROVIDER_UNVERIFIED", "provider": name}
    if not enabled:
        return {"state": "blocked", "reason": "NO_ENABLED_PROVIDER"}
    return {"state": "waiting_for_limit", "reason": "NO_ELIGIBLE_PROVIDER"}
