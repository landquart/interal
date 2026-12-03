"""Conservative recognition of direct donor terms outside translation quotes."""
import re
Q=re.compile(r"«[^»]*»|\"[^\"]*\"")
def link_candidates(text,rx):
    evidence=Q.sub("",text)
    for m in rx.finditer(evidence):
        before=evidence[max(0,m.start()-55):m.start()]
        if re.search(r"\b(?:derivad[oa] (?:de|del)|(?:del|de) (?:latín |francés )?|formado por|compuesto de)\s*$",before,re.I):
            return True
    return False
