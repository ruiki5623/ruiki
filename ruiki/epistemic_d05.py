"""D05: bounded explanatory view over existing evidence ledger.

Trusted host use only. Stances and origins are annotations, not proof of truth.
No new ledger, no changes to existing eligibility or claim fingerprint.
"""
import json
from tempfile import TemporaryDirectory
from pathlib import Path
from .runtime import Runtime
from .store import digest

MAX_LINKS=128


def explain(runtime, claim):
    if not isinstance(runtime,Runtime) or type(claim) is not str or not 1<=len(claim)<=256:
        raise ValueError("D05_CLAIM")
    with runtime.tx():
        count=runtime.db.execute("SELECT count(*) FROM evidence WHERE claim=?",(claim,)).fetchone()[0]
        if count>MAX_LINKS:
            raise ValueError("D05_BUDGET")
        state,fp=runtime._claim(claim)
        rows=runtime.db.execute("""SELECT e.id,e.rev,e.stance,s.origin,r.active,h.rev
            FROM evidence e JOIN source s ON s.id=e.id
            JOIN source_rev r ON r.id=e.id AND r.rev=e.rev
            JOIN source_head h ON h.id=e.id WHERE e.claim=?
            ORDER BY e.id,e.rev,e.stance,s.origin""",(claim,)).fetchall()
        if len(rows)!=count:
            raise ValueError("D05_INTEGRITY")
        current=set()
        historical=set()
        for sid,rev,stance,origin,active,head in rows:
            target=current if active==1 and rev==head else historical
            target.add((sid,rev,stance,origin))
        support={r[3] for r in current if r[2]=="support"}
        contrary={r[3] for r in current if r[2]=="contradict"}
        return {"claim":claim,"state":state,"fingerprint":fp,
                "support_origin_labels":len(support),"contrary_origin_labels":len(contrary),
                "current_links":len(current),"historical_links":len(historical),
                "classification":"ANNOTATED_EVIDENCE_NOT_VERIFIED_TRUTH",
                "independence_verified":False,"promotion":"NOT_AUTHORIZED"}


def experiment():
    results=[]
    with TemporaryDirectory(prefix="ruiki-d05-") as tmp:
        r=Runtime(Path(tmp)/"ledger.db")
        try:
            def observe(label,want,s,c):
                v=explain(r,"claim")
                results.append({"id":label,"state":v["state"],"support":v["support_origin_labels"],
                                "contrary":v["contrary_origin_labels"],
                                "oracle_pass":v["state"]==want and v["support_origin_labels"]==s
                                and v["contrary_origin_labels"]==c and not v["independence_verified"]})
                return v
            observe("empty","unknown",0,0)
            for sid,origin in (("a","origin1"),("copy","origin1")):
                r.publish(sid,origin,1,"supports")
                r.link("claim",sid,1,"support","supports")
            observe("correlated_labels","partial",1,0)
            r.publish("b","origin2",1,"supports")
            r.link("claim","b",1,"support","supports")
            old=observe("two_labels","supported",2,0)
            r.publish("c","origin3",1,"contradicts")
            r.link("claim","c",1,"contradict","contradicts")
            observe("counterevidence","contested",2,1)
            r.publish("c","origin3",2,"withdrawn",active=False)
            new=observe("withdrawn_contrary","supported",2,0)
            results.append({"id":"fingerprint_changed","oracle_pass":old["fingerprint"]!=new["fingerprint"]})
            r.publish("b","origin2",2,"withdrawn",active=False)
            observe("support_withdrawn","partial",1,0)
        finally:
            r.db.close()
    return {"experiment":"D05","status":"PASS" if all(x["oracle_pass"] for x in results) else "FAIL",
            "cases":results,"promotion":"NOT_AUTHORIZED","holdout":"NOT_ACCESSED",
            "limits":"Synthetic trusted annotations; source independence, entailment and external truth not established."}


def main():
    r=experiment()
    print(json.dumps(r,indent=2,allow_nan=False))
    return 0 if r["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
