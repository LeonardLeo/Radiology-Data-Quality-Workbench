"""Conservative view vocabulary for explicit technique/exam text only.
No diagnostic semantics, free-text display, NLP disease extraction or inference.
"""
import re

ALIASES={"AP":"AP","PA":"PA","LATERAL":"LATERAL","LL":"LATERAL","RL":"LATERAL","FRONTAL":"FRONTAL"}
SECTION=re.compile(r"(?im)^\s*(TECHNIQUE|EXAM(?:INATION)?|PROCEDURE|HISTORY|INDICATION|COMPARISON|FINDINGS|IMPRESSION|CONCLUSION|REASON|RECOMMENDATION)\s*:\s*")
TOKEN=re.compile(r"\b(?:antero[- ]?posterior|postero[- ]?anterior|AP|PA|frontal|(?:left |right )?lateral)\b",re.I)
UNSAFE=re.compile(r"\b(?:prior|previous|comparison|compared|recommend(?:ed)?|planned|requested|consider|if|without|not|no|unable|cannot|could not|declined|instead|versus|vs)\b",re.I)
MAX_TEXT=100_000

def canonical(view):
    return ALIASES.get(view.upper(),"") if isinstance(view,str) else ""

def compatible(a,b):
    a,b=canonical(a),canonical(b)
    if not a or not b:return False
    return a==b or ("FRONTAL" in {a,b} and bool({a,b}&{"AP","PA"}))

def extract_views(text):
    """Only explicitly headed current-exam clauses. Abstain on ambiguity."""
    if not isinstance(text,str) or len(text)>MAX_TEXT:return ()
    sections=list(SECTION.finditer(text))
    found=set()
    for i,m in enumerate(sections):
        if m.group(1).upper() not in {"TECHNIQUE","EXAM","EXAMINATION","PROCEDURE"}:continue
        body=text[m.end():sections[i+1].start() if i+1<len(sections) else len(text)]
        # Reject ambiguous, historical or prospective clauses instead of negation guessing.
        for clause in re.split(r"[.;\n]+",body):
            if UNSAFE.search(clause):continue
            for token in TOKEN.findall(clause):
                t=token.upper().replace("-","").replace(" ","")
                if t=="ANTEROPOSTERIOR":found.add("AP")
                elif t=="POSTEROANTERIOR":found.add("PA")
                elif t.endswith("LATERAL"):found.add("LATERAL")
                else:found.add(t)
    return tuple(sorted(found))

def contradicts(view,views):
    return bool(canonical(view) and views and not any(compatible(view,v) for v in views))
