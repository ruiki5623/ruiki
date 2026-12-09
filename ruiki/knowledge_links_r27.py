"""Bounded, source-labelled links among explicitly selected note revisions."""
from hashlib import sha256
import re
from .snapshot_r27 import snapshot_notes, CONTRACT
from .workflow import MAX_STEPS
from .personal import MAX_TEXT

LINK = re.compile(r"\[\[([^\[\]\r\n]{1,100})\]\]")
GRAPH_CONTRACT = "literal_wikilinks_in_selected_note_snapshot_v1"


def build_links(data):
    """A literal [[key]] is a textual reference, not factual support or causation.
    No automatic traversal, implicit expansion, semantic matching or DB writes.
    """
    if not isinstance(data,dict) or data.get("contract")!=CONTRACT:
        raise ValueError("SNAPSHOT_REQUIRED")
    rows=data["rows"]
    if not isinstance(rows,dict) or not 1<=len(rows)<=MAX_STEPS:
        raise ValueError("GRAPH_SCOPE")
    nodes={}
    for key,row in rows.items():
        if row is None:
            continue
        if row["key"]!=key or row["revoked"]!=0 or type(row["id"]) is not int or row["id"]<1:
            raise ValueError("GRAPH_REVISION")
        body=row["body"].encode("utf-8")
        if not 1<=len(body)<=MAX_TEXT:
            raise ValueError("GRAPH_BODY")
        nodes[key]={"key":key,"revision":row["id"],"source":row["source"],
                    "source_digest":row["digest"],"body_sha256":sha256(body).hexdigest(),
                    "recorded":row["recorded"]}
    edges=[]
    unresolved=0
    for key,node in nodes.items():
        text=rows[key]["body"]
        seen=set()
        for match in LINK.finditer(text):
            target=match.group(1)
            if target not in nodes:
                unresolved+=1
                continue
            if target==key or target in seen:
                continue
            seen.add(target)
            # Character offsets refer to this exact source body/revision.
            edges.append({"from":key,"to":target,"kind":"literal_reference",
                          "from_revision":node["revision"],
                          "to_revision":nodes[target]["revision"],
                          "source_body_sha256":node["body_sha256"],
                          "evidence":match.group(0),"span":list(match.span()),
                          "trust":"unverified_user_note"})
    return {"contract":GRAPH_CONTRACT,"nodes":list(nodes.values()),"edges":edges,
            "missing":[key for key in rows if rows[key] is None],
            "unresolved_occurrences":unresolved,
            "status":"PARTIAL" if unresolved or any(row is None for row in rows.values()) else "OBSERVED",
            "scope":"selected_keys_only",
            "limitations":"Textual links only; not support, dependency, causality, truth or live state."}


def read_link_snapshot(path,run):
    data=snapshot_notes(path,run)
    return data,build_links(data)
