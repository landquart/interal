"""Independent proof checks for document-based 6.4.3 model ranking."""
from collections import defaultdict
import math
import re

MODERN_EQUIVALENCE=re.compile(
    r"\b(equivalent to|morphologically|analy[sz]able as|formally equivalent to|"
    r"équivaut à|équivalent de|morphologiquement|analysable comme|"
    r"synchron betrachtet|morphologisch|equivale a|morfológicamente|"
    r"equivalente a|morfologicamente|морфологически|синхронно)\b",re.I)
HISTORICAL_WORDING=re.compile(r"\b(borrowed|inherited|from (?:latin|medieval|late|old|middle)|"
    r"emprunt|ancien|hérité|empréstito|heredado|dal latino|herkunft|заимствовано|латинск)\b",re.I)

def current_template_status(prose,structural_template_exists,earliest_attested_path_exists):
    """A modern equivalent cannot outrank a distinct documented historical path."""
    if not structural_template_exists:return "no_structure"
    if earliest_attested_path_exists:return "directed_history_controls_component"
    text=" ".join(prose) if isinstance(prose,list) else prose
    if isinstance(text,str) and MODERN_EQUIVALENCE.search(text) and HISTORICAL_WORDING.search(text):
        return "modern_reanalysis_needs_historical_branch"
    return "direct_current_formation_not_automatically_first"

def bounds(value):
    if len(value)!=2 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) for x in value):
        raise ValueError("finite F interval required")
    lower,upper=value
    if not 0<=lower<=upper<=100:raise ValueError("invalid F interval")
    return lower,upper

def select(model,rows,complete_inventory):
    """Strict dominance in an eligible and fully scoped pool, keeping old members."""
    kept=[r["scope"] for r in rows]
    if len(set(kept))!=len(kept):raise ValueError("duplicate lexical reading scope")
    scope={}
    uncertain=[]
    for x in rows:
        lo,hi=bounds(x["F"])
        if x["model"]!=model and x["first_component_proven"]:continue
        if x["excluded"]:continue
        if not x["confirmed_membership"] or not x["first_component_proven"] or not x["exact_lexeme_frequency"]:
            uncertain.append((x["scope"],hi))
            continue
        scope.setdefault(x["lexeme"],[]).append((lo,hi,x["scope"]))
    # The approved score is one value for the exact same lexical identity.
    # Independently supported bounds all constrain it; never average or sum
    # readings, and do not hide disjoint proofs behind a widened union.
    group={key:(max(x[0] for x in items),min(x[1] for x in items)) for key,items in scope.items()}
    incompatible=sorted(key for key,(lo,hi) in group.items() if lo>hi)
    if incompatible:
        return {"representative_lexeme":None,"representative_scope":None,"possible_lexemes":sorted(group),
                "open_competitors":sorted(x[0] for x in uncertain),"archived_scopes_retained":kept,
                "incompatible_lexeme_intervals":incompatible,"reason":"incompatible_same_lexeme_frequency_intervals"}
    floor=max((k[0] for k in group.values()),default=0)
    leaders=sorted(k for k,v in group.items() if v[1]>=floor)
    open_competitors=sorted(k for k,hi in uncertain if hi>=floor)
    result={"representative_lexeme":None,"representative_scope":None,"possible_lexemes":leaders,
            "open_competitors":open_competitors,"archived_scopes_retained":kept}
    if not complete_inventory:
        return {**result,"reason":"candidate_inventory_incomplete"}
    if len(leaders)!=1 or open_competitors:
        return {**result,"reason":"intervals_overlap_or_scope_unset"}
    one=leaders[0]
    if group[one][0]<=0:return {**result,"reason":"no_confirmed_positive_lexeme_frequency"}
    r=scope[one]
    return {**result,"reason":"strict_lexeme_dominance","representative_lexeme":one,
            "representative_scope":r[0][2] if len(r)==1 else None}
