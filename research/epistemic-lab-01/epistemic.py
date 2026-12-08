"""Synthetic, in-memory research demonstrator. Not a security boundary or truth oracle."""
from dataclasses import dataclass
from fractions import Fraction

@dataclass(frozen=True)
class Evidence:
    key: tuple[str, str]  # exact proposition ID, exact scope ID
    polarity: bool
    origin: str
    verified: bool  # assigned by trusted fixture/harness, NEVER from user/model text

class Ledger:
    def __init__(self, limit=256):
        if type(limit) is not int or not 1 <= limit <= 4096:
            raise ValueError('limit')
        self.limit=limit
        self.nodes={}
        self.revoked=set()

    def _add(self, name, node):
        if type(name) is not str or not name or name in self.nodes or len(self.nodes)>=self.limit:
            raise ValueError('duplicate or budget')
        self.nodes[name]=node

    def observe(self, name, evidence):
        if type(evidence) is not Evidence or type(evidence.key) is not tuple or len(evidence.key)!=2 or any(type(x) is not str or not x for x in evidence.key) or type(evidence.polarity) is not bool or type(evidence.verified) is not bool or type(evidence.origin) is not str or not evidence.origin:
            raise ValueError('invalid evidence')
        self._add(name,evidence)

    def derive(self, name, key, polarity, alternatives):
        # Each alternative is an AND set; alternatives are OR. Only earlier IDs allowed.
        # Trusted fixtures supply already-reviewed rules; this is not a semantic proof checker.
        if type(key) is not tuple or len(key)!=2 or any(type(x) is not str or not x for x in key) or type(polarity) is not bool or type(alternatives) is not tuple or not alternatives or len(alternatives)>self.limit:
            raise ValueError('invalid rule')
        for group in alternatives:
            if type(group) is not tuple or not group or len(group)>self.limit or any(type(x) is not str or x not in self.nodes for x in group) or len(set(group))!=len(group):
                raise ValueError('invalid dependency')
        self._add(name,(key,polarity,alternatives))

    def revoke(self,name):
        if name not in self.nodes: raise ValueError('unknown ID')
        self.revoked.add(name)

    def active(self):
        # Conservative contradiction handling: conflicted premises cannot justify a new claim.
        # This tiny prototype accepts only acyclic dependencies but semantic conflicts may
        # arrive later; use monotone removal until stable. A conflict can over-block valid paths.
        active={n for n,v in self.nodes.items() if n not in self.revoked and (not isinstance(v,Evidence) or v.verified)}
        for _ in range(len(self.nodes)+1):
            signs={}
            for n in active:
                v=self.nodes[n]; k,p=(v.key,v.polarity) if isinstance(v,Evidence) else v[:2]
                signs.setdefault(k,set()).add(p)
            conflict={k for k,v in signs.items() if len(v)>1}
            remove=set()
            for n in active:
                v=self.nodes[n]
                if isinstance(v,Evidence): continue
                def usable(d):
                    item=self.nodes[d]; k=item.key if isinstance(item,Evidence) else item[0]
                    return d in active and k not in conflict
                if not any(all(usable(d) for d in group) for group in v[2]): remove.add(n)
            if not remove: return active
            active-=remove
        raise RuntimeError('iteration budget')

    def status(self,key):
        roots={True:set(),False:set()}
        active=self.active()
        # provenance root sets; multiplicity of copied observations never used as votes.
        signs={}
        for n in active:
            v=self.nodes[n]; k,p=(v.key,v.polarity) if isinstance(v,Evidence) else v[:2]
            signs.setdefault(k,set()).add(p)
        conflicts={k for k,v in signs.items() if len(v)>1}
        def usable(d):
            v=self.nodes[d]; k=v.key if isinstance(v,Evidence) else v[0]
            return d in origins and k not in conflicts
        origins={}
        for n,v in self.nodes.items():
            if n not in active: continue
            if isinstance(v,Evidence):
                k,p=v.key,v.polarity; origins[n]={v.origin}
            else:
                k,p,groups=v; origins[n]=set().union(*(set().union(*(origins[d] for d in g)) for g in groups if all(usable(d) for d in g)))
            if k==key: roots[p].update(origins[n])
        state='CONFLICT' if roots[True] and roots[False] else 'SUPPORTED' if roots[True] else 'REFUTED' if roots[False] else 'UNKNOWN'
        return state, roots


def binary_effect_bounds(treated_success, treated_total, control_success, control_total):
    """Finite-population ATE bounds under consistency, binary outcomes, no interference;
    no exchangeability or randomized assignment assumption. No inference to other populations.
    """
    vals=(treated_success,treated_total,control_success,control_total)
    if any(type(v) is not int for v in vals) or not (0<=treated_success<=treated_total and 0<=control_success<=control_total) or min(treated_total,control_total)<=0:
        raise ValueError('invalid counts')
    n=treated_total+control_total
    return (Fraction(treated_success-control_success-treated_total,n),Fraction(treated_success+control_total-control_success,n))
