"""Optional durable case-creation receipts; values remain bound SQL parameters."""
import json
import re


class InvalidRequestKey(ValueError):
    pass


class RequestConflict(ValueError):
    pass


def validated_key(value):
    if value is not None and not re.fullmatch(r"[A-Za-z0-9._:-]{1,128}", value):
        raise InvalidRequestKey("Use an opaque Idempotency-Key with 1-128 ASCII token characters")
    return value


def request_scope(access, principal):
    values = ["bearer", access.issuer, access.audience, principal.subject] if principal else ["fixture"]
    return json.dumps(values, separators=(",", ":"), ensure_ascii=True)


def replay_case(connection, scope, key, event_id, note):
    row = connection.execute(
        "SELECT r.case_id,c.event_id,c.note FROM demo_case_request r "
        "LEFT JOIN demo_case c ON c.id=r.case_id WHERE r.actor_scope=? AND r.request_key=?",
        (scope, key)).fetchone()
    if row is None:
        return None
    if row["event_id"] != event_id or row["note"] != note:
        raise RequestConflict("This request key is already bound to another case-creation payload")
    return row["case_id"]
