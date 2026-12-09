"""D02: read-only structural grouping of existing R27 skills.

A matching shape is a review lead, not semantic equivalence or merge authority.
"""
import json
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from .skills_r27 import SkillBook, SLOT, MAX_SKILLS
from .workflow import PlanRun, compile_plan


def shape(row):
    # Caller obtains integrity-checked row from SkillBook.get.
    steps = compile_plan(row["source"])
    lines = row["template"].splitlines()
    if len(lines) != len(steps):
        raise ValueError("D02_SHAPE")
    return tuple((step.kind, "slot", None) if line.endswith(SLOT)
                 else (step.kind, "literal", step.value)
                 for line, step in zip(lines, steps))


def inspect(book):
    """Consistent local read transaction; no promotion or registry mutation."""
    if not isinstance(book, SkillBook) or book.db.in_transaction:
        raise ValueError("D02_BOOK")
    groups = {}
    book.db.execute("BEGIN")
    try:
        if book.db.execute("SELECT count(*) FROM skills").fetchone()[0] > MAX_SKILLS:
            raise ValueError("D02_QUOTA")
        active = [r for r in book.list() if r["active"]]
        for meta in active:
            row = book.get(meta["name"])
            key = shape(row)
            groups.setdefault(key, []).append({"name":row["name"],"digest":row["digest"]})
        candidates = [{"shape_sha256":sha256(json.dumps(key,ensure_ascii=False,
                       separators=(",",":")).encode("utf-8")).hexdigest(),
                       "members":members,"steps":len(key)}
                      for key,members in groups.items() if len(members)>1]
    finally:
        book.db.rollback()
    return {"active":len(active),"distinct_shapes":len(groups),
            "groups":candidates,"promotion":"NOT_AUTHORIZED",
            "scope":"structural review only; distinct identities and source pins retained"}


def completed(text):
    run = PlanRun(text)
    while run.state == "READY":
        run.begin()
        run.finish(True, "synthetic fixture, no tool executed")
    return run


def experiment():
    with TemporaryDirectory(prefix="ruiki-d02-") as tmp:
        path = Path(tmp)/"skills.db"
        with SkillBook(path) as b:
            for name,text,sample in (
                ("a","tìm file ESP32\ntra wikipedia ESP32","ESP32"),
                ("b","/find-file UART\n/wiki UART","UART"),
                ("c","tra wikipedia PWM\ntìm file PWM","PWM"),
                ("d","tìm file ADC\ntra wikipedia ESP32","ADC"),
                ("e","tìm file ADC\ntra wikipedia I2C","ADC"),
                ("f","tìm file ESP32\ntra wikipedia ESP32",""),
                ("g","tìm file CAN\ntra wikipedia CAN","CAN"),
            ):
                b.save(name,completed(text),sample=sample,observed=True)
            b.revoke("g")
            before = path.read_bytes()
            result = inspect(b)
            actual = [tuple(m["name"] for m in g["members"]) for g in result["groups"]]
            ok = (result["active"]==6 and result["distinct_shapes"]==5
                  and actual==[("a","b")] and path.read_bytes()==before
                  and b.replay("a","SPI").steps==b.replay("b","SPI").steps
                  and b.replay("a","SPI").pins!=b.replay("b","SPI").pins)
    return {"experiment":"D02","status":"PASS" if ok else "FAIL",
            **result,"holdout":"NOT_ACCESSED",
            "limits":"No storage savings, semantic equivalence or automatic merging measured."}


def main():
    result=experiment()
    print(json.dumps(result,indent=2,allow_nan=False))
    return 0 if result["status"]=="PASS" else 1


if __name__=="__main__":
    raise SystemExit(main())
