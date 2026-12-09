"""D01 isolated context projection pilot for synthetic typed observations.

No persistent store, model calls, app integration, or external dependencies.
Only this fixture schema permits deferring diagnostic_detail. Do not apply to
arbitrary notes, logs, safety evidence, system prompts or temporal sequences.
"""
import hashlib
import json


FIELDS = frozenset(("scope", "key", "revision", "status", "value", "unit",
                    "guard", "diagnostic_detail"))
MAX_SOURCE = 8192
MAX_FIELD = 256


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("utf-8")


def validate(row):
    if type(row) is not dict or set(row) != FIELDS:
        raise ValueError("D01_SCHEMA")
    for key in ("scope", "key", "unit", "guard"):
        value = row[key]
        if type(value) is not str or not value.strip() or len(value.encode("utf-8")) > MAX_FIELD:
            raise ValueError("D01_REQUIRED_FIELD")
    if type(row["revision"]) is not int or row["revision"] < 1:
        raise ValueError("D01_REVISION")
    status = row["status"]
    if status not in ("PASS", "FAIL", "UNKNOWN"):
        raise ValueError("D01_STATUS")
    if status == "UNKNOWN":
        if row["value"] is not None:
            raise ValueError("D01_VALUE")
    elif type(row["value"]) is not int:
        raise ValueError("D01_VALUE")
    if type(row["diagnostic_detail"]) is not str:
        raise ValueError("D01_DETAIL")
    raw = encode(row)
    if len(raw) > MAX_SOURCE:
        raise ValueError("D01_SOURCE_BUDGET")
    return raw


def project(row, *, scope):
    """Caller supplies the authorized scope and current host-owned record.
    Return None if compact representation would not reduce serialized bytes.
    """
    raw = validate(row)
    if row["scope"] != scope:
        raise ValueError("D01_SCOPE")
    compact = {k: row[k] for k in FIELDS if k != "diagnostic_detail"}
    compact["source_sha256"] = hashlib.sha256(raw).hexdigest()
    compact["deferred"] = "diagnostic_detail"
    preview = encode(compact)
    return preview if len(preview) < len(raw) else None


def recover(current, preview, *, scope, approved=False):
    """Recompute preview against current record; no access by digest alone.
    Approval is a caller-provided gate, not a production authorization system.
    """
    if approved is not True:
        raise ValueError("D01_APPROVAL")
    expected = project(current, scope=scope)
    if type(preview) is not bytes or expected is None or preview != expected:
        raise ValueError("D01_STALE_OR_TAMPERED")
    return validate(current)


def fixture(index, status, value, detail):
    return {"scope":"synthetic-lab", "key":"sensor-"+str(index), "revision":1,
            "status":status, "value":value, "unit":"rpm",
            "guard":"measurement required; no inference from PWM",
            "diagnostic_detail":detail}


def experiment():
    fixtures = [
        fixture(1,"PASS",240,"fixture diagnostic padding; "*32),
        fixture(2,"FAIL",0,"fixture diagnostic padding; "*24),
        fixture(3,"UNKNOWN",None,"fixture diagnostic padding; "*16),
        fixture(4,"PASS",12,""),
    ]
    rows = []
    for index, row in enumerate(fixtures):
        raw = validate(row)
        packed = project(row, scope="synthetic-lab")
        expected_compact = index < 3
        if packed is None:
            delivered = raw
            valid = not expected_compact
        else:
            decoded = json.loads(packed)
            # Explicit fixture oracle independent of field selection implementation.
            valid = (expected_compact and decoded["scope"] == "synthetic-lab"
                     and decoded["key"] == "sensor-"+str(index+1)
                     and decoded["revision"] == 1
                     and decoded["status"] == ("PASS","FAIL","UNKNOWN")[index]
                     and decoded["value"] == (240,0,None)[index]
                     and decoded["unit"] == "rpm"
                     and decoded["guard"] == "measurement required; no inference from PWM"
                     and decoded["deferred"] == "diagnostic_detail"
                     and recover(row,packed,scope="synthetic-lab",approved=True) == raw)
            delivered = packed
        rows.append({"id":index+1, "pass":valid, "raw_bytes":len(raw),
                     "delivered_bytes":len(delivered), "projected":packed is not None})
    raw_total = sum(r["raw_bytes"] for r in rows)
    delivered_total = sum(r["delivered_bytes"] for r in rows)
    return {"experiment":"D01", "status":"PASS" if all(r["pass"] for r in rows)
            and delivered_total < raw_total else "FAIL", "cases":rows,
            "raw_bytes":raw_total, "delivered_bytes":delivered_total,
            "scope":"public synthetic typed records; initial payload bytes only",
            "holdout":"NOT_ACCESSED", "promotion":"NOT_AUTHORIZED",
            "limits":"No model tokens, semantic equivalence, latency, or production security claim."}


def main():
    result = experiment()
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
