"""D06: pure feedback comparison for bounded synthetic measurements.

No device control, automatic retry, sensing, model calls or external effects.
"""
from dataclasses import dataclass
import json
import math

UNITS = frozenset(("rpm","ms","mm"))
MAX_SAMPLES = 64


@dataclass(frozen=True)
class Target:
    unit: str
    low: float
    high: float
    budget: int


@dataclass(frozen=True)
class Observation:
    seq: int
    unit: str
    value: float | None
    measured: bool


def number(x):
    return type(x) in (int,float) and abs(x)<=1e12 and math.isfinite(x)


def assess(target, observations):
    """Only ordered, independently provided measurement values count.

    Reports status, not an action command. Unknown/fault terminates assessment.
    """
    if (type(target) is not Target or target.unit not in UNITS
        or not number(target.low) or not number(target.high)
        or not 0<=target.low<=target.high or type(target.budget) is not int
        or not 1<=target.budget<=MAX_SAMPLES):
        raise ValueError("D06_TARGET")
    if type(observations) not in (tuple,list) or len(observations)>target.budget:
        raise ValueError("D06_BUDGET")
    for i,o in enumerate(observations,1):
        if (type(o) is not Observation or type(o.seq) is not int or o.seq!=i
            or o.unit!=target.unit or type(o.measured) is not bool):
            raise ValueError("D06_OBSERVATION")
        if o.value is not None and (not number(o.value) or o.value<0):
            raise ValueError("D06_VALUE")
    if not observations:
        return {"status":"UNKNOWN","reason":"NO_MEASUREMENT","used":0}
    for i,o in enumerate(observations,1):
        if o.measured is not True or o.value is None:
            return {"status":"UNKNOWN","reason":"UNVERIFIED_MEASUREMENT","used":i}
        if target.low<=o.value<=target.high:
            return {"status":"PASS","reason":"IN_RANGE","used":i}
    return {"status":"FAIL" if len(observations)==target.budget else "OUT_OF_RANGE",
            "reason":"BUDGET_EXHAUSTED" if len(observations)==target.budget else "MORE_EVIDENCE_NEEDED",
            "used":len(observations)}


def experiment():
    cases=(
        ("fan",Target("rpm",230,250,3),[Observation(1,"rpm",180,True),Observation(2,"rpm",240,True)],"PASS",2),
        ("network",Target("ms",0,50,2),[Observation(1,"ms",80,True),Observation(2,"ms",70,True)],"FAIL",2),
        ("cad",Target("mm",9,11,2),[Observation(1,"mm",10,True)],"PASS",1),
        ("pwm_not_rpm",Target("rpm",230,250,3),[Observation(1,"rpm",240,False)],"UNKNOWN",1),
        ("sensor_fault",Target("rpm",230,250,3),[Observation(1,"rpm",None,True),Observation(2,"rpm",240,True)],"UNKNOWN",1),
        ("partial",Target("ms",0,50,2),[Observation(1,"ms",80,True)],"OUT_OF_RANGE",1),
        ("empty",Target("mm",9,11,2),[],"UNKNOWN",0),
    )
    results=[]
    for name,target,observations,want,count in cases:
        out=assess(target,observations)
        results.append({"id":name,**out,"oracle_pass":out["status"]==want and out["used"]==count})
    return {"experiment":"D06","status":"PASS" if all(r["oracle_pass"] for r in results) else "FAIL",
            "cases":results,"promotion":"NOT_AUTHORIZED","holdout":"NOT_ACCESSED",
            "limits":"Authored public fixtures; measured flag is caller assertion, not sensor attestation. No control action."}


def main():
    result=experiment()
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
