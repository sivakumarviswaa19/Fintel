import hashlib
import json

def generate_event_key(event:dict)->str:
    """Generates a unique event key to avoid duplicate events"""
    identity = {
        "event_type": event["event_type"].strip().lower(),
        "subject": event["subject"].strip().lower(),
        "event_stage": event["event_stage"].strip().lower(),
        "event_date": event["event_date"]
    }

    canonical = json.dumps(identity,sort_keys=True,separators=(",", ":"))

    return hashlib.sha256(canonical.encode()).hexdigest()