"""Deterministic failure routing. Model text is evidence, never authority."""
from hashlib import sha256
import re
CLASSES={
 "CODE_DEFECT":("code","REPAIR_CODE"),
 "TEST_DEFECT":("test","REGEN_TESTS"),
 "CONTEXT_CAPACITY":(None,"REPLAN_CONTEXT"),
 "INFRA":("infra","WAIT_FOR_REPAIR"),
 "SPEC_CONFLICT":(None,"NEEDS_HUMAN"),
 "POLICY":(None,"NEEDS_HUMAN"),
 "QUOTA":(None,"WAIT_FOR_QUOTA"),
 "UNKNOWN":(None,"RECONCILE"),
}
def classify(signal):
    if not isinstance(signal,dict) or set(signal)!={"code","detail","known"} or type(signal["known"]) is not bool:
        raise ValueError("Invalid failure signal")
    if not isinstance(signal["detail"],str) or not signal["detail"].strip() or len(signal["detail"])>2000:
        raise ValueError("Invalid failure evidence")
    code=signal["code"] if signal["known"] and signal["code"] in CLASSES else "UNKNOWN"
    pool,action=CLASSES[code]
    fp=sha256(re.sub(r"\s+"," ",signal["detail"].strip()).encode()).hexdigest()
    return {"class":code,"pool":pool,"action":action,"fingerprint":fp}
def legacy_context_failure(reason):
    # Only controller-generated capacity errors; not free-form reviewer advice.
    if not isinstance(reason,str):return None
    prefixes=("Invalid code or context: Candidate exceeds derived reviewer budget of ","Invalid code or context: Reviewer context exceeds safe bound","Invalid code or context: Review context exceeds configured limit; do not truncate","Invalid contract: Review budget too small for ","Invalid contract: Contract too large for independent review")
    if reason.startswith(prefixes):
        return classify({"code":"CONTEXT_CAPACITY","detail":reason,"known":True})
    return None
def route(signal, counters, limits, previous=None):
    v = classify(signal)
    pool = v["pool"]
    out = dict(counters)
    if pool is not None:
        count = out.get(pool)
        limit = limits.get(pool)
        if type(count) is not int or type(limit) is not int or count < 0 or limit < 0:
            raise ValueError("Invalid budget")
        if count >= limit:
            return dict(v, action="BLOCKED_BUDGET", counters=out)
        if v["class"] == "CODE_DEFECT" and previous == v["fingerprint"]:
            return dict(v, action="NEEDS_HUMAN", counters=out)
        out[pool] = count + 1
    return dict(v, counters=out)
