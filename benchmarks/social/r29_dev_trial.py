"""Opt-in synthetic development trial; never add results to the training corpus."""
from argparse import ArgumentParser
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path
import json
import re

from benchmarks.r29_language import compare, revision, ROOT
from ruiki.companion_r28 import Endpoint
from ruiki.mind_r29 import CommunicationProfile
from ruiki.social.paths import guarded

CASES=Path(__file__).with_name("r29_language_dev84.json")
def main(argv=None):
    p=ArgumentParser(description=__doc__)
    p.add_argument("--port",type=int,default=8080)
    p.add_argument("--model",default="local")
    p.add_argument("--reported-model-sha256",required=True)
    p.add_argument("--output-dir",type=Path,required=True)
    p.add_argument("--limit",type=int,default=6)
    p.add_argument("--approve-local-context",action="store_true")
    a=p.parse_args(argv)
    if not a.approve_local_context or not re.fullmatch("[0-9a-fA-F]{64}",a.reported_model_sha256) or not 1<=a.limit<=84:
        p.error("owner approval, model SHA and a bounded case count are required")
    raw=CASES.read_bytes()
    # Round-robin through the 14 categories to avoid only testing greetings.
    cases=json.loads(raw)
    ordered=[cases[i+j] for j in range(6) for i in range(0,84,6)][:a.limit]
    out=guarded(a.output_dir)
    out.mkdir(parents=True,exist_ok=False)
    profile=CommunicationProfile()
    endpoint=Endpoint(a.port,a.model)
    blind,key=compare(endpoint,ordered,profile=profile)
    metadata={"candidate_commit":revision(ROOT),"dataset_sha256":sha256(raw).hexdigest(),
              "model":asdict(endpoint),"owner_reported_model_sha256":a.reported_model_sha256,
              "profile":profile.document(),"note":"development only; no training; human score required","cases":key}
    for name,body in (("review.json",blind),("owner-key.json",metadata)):
        with (out/name).open("x",encoding="utf-8") as f:
            json.dump(body,f,ensure_ascii=True,indent=2,allow_nan=False)
    print(f"Recorded {len(ordered)} development cases, manual scoring required.")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
