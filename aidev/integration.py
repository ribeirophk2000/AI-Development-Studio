"""Import boundary for future software-development requests."""
REQUIRED=("problem_description","diagnostic_evidence","relevant_logs","reproduction_instructions","expected_behavior","acceptance_criteria","priority")
def validate_request(payload):
    if not isinstance(payload,dict): raise ValueError("request must be an object")
    missing=[key for key in REQUIRED if key not in payload]
    if missing: raise ValueError("missing fields: "+", ".join(missing))
    if payload["priority"] not in {"low","normal","high","critical"}: raise ValueError("invalid priority")
    return {key:payload[key] for key in REQUIRED}
