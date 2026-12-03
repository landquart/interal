"""Separate TLFi primary donors from targets of comparisons and parallel article headwords."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from pathlib import Path
import gzip,json,re
from lxml import html
from inventory_model_frequency_scopes import dump
from extract_fr_tlfi_direct_formation_cues import LATION
from verify_english_gcide_first_models import load

MAIN=re.compile(r"\b(?:dér\.|dérivé(?:e)?|formé(?:e)?)\s+(?:de|du|d['’])",re.I)
PARALLEL=re.compile(r"(?:^|[.;—])\s*(?:I|II|III|IV|V)\s*(?:(?:\.\s*)?[—-]|\.|\))\s*[\wœ-]{2,}",re.I)
COMPARE=re.compile(r"\b(?:d['’]\s*apr(?:ès|\.)|sur le modèle de|d['’]après le modèle|par imitation de|sur l['’]exemple|cf\.|comparez)(?=\s|[,;]|$)",re.I)
ALT=re.compile(r"\b(?:soit|peut-être|plutôt|alternativement)\b",re.I)
def outside_parentheses(text):
    even=[];offset=[];dep=0
    for i,c in enumerate(text):
        if c=="(":dep+=1
        if dep==0:even.append(c);offset.append(i)
        if c==")":dep=max(0,dep-1)
    return "".join(even),offset
def role(prose,m):
    bare,coords=outside_parentheses(prose)
    if m.start() not in coords:return "parenthetical_comparison_or_reading_needs_exact_review"
    i=coords.index(m.start())
    if len(PARALLEL.findall(bare))>=2:return "parallel_headword_article_does_not_establish_this_lemma_donor"
    before=bare[:i]
    # Date attestations and parenthetical literary references do not own
    # the historical direction. Only an explicit lexical
    # derivational clause followed by a source-comparison operator can
    # reclassify the apparent borrowing.
    earlier=list(MAIN.finditer(before))
    if earlier:
        context=before[earlier[-1].start():]
        alternative=ALT.search(context)
        compare=COMPARE.search(context)
        if alternative:return "explicit_alternative_or_uncertainty"
        if compare and not re.search(r"[.!?]\s+(?:Le|La|Les|Il|Elle|Emprunté|Empruntée)\b",context[compare.end():]):return "comparative_lexeme_historical_origin_not_direct_donor"
    return "literal_donor_eligible_for_exact_reading_review"

def run(w,cache):
    name="fr-tlfi-priority-documentary-routes.full"
    a=load(w,name,"output_sha256")
    r=[];t=Counter()
    for e in a:
        if e["status"]!="exact_head_and_POS_one_history":continue
        p=cache/(sha256(e["url"].encode()).hexdigest()+".html"); raw=p.read_bytes()
        if sha256(raw).hexdigest()!=e["article_sha256"]:raise ValueError("changed current publisher source")
        tree=html.fromstring(raw)
        s,=[q for q in tree.xpath('//*[contains(concat(" ",normalize-space(@class)," ")," s-etymology ")]') if q.text_content().strip()]
        h=" ".join(s.text_content().split())
        if sha256(h.encode()).hexdigest()!=e["history_observation_slots"][0]["text_sha256"]:raise ValueError("article boundary changed")
        tokens=[]
        for m in LATION.finditer(h):
            status=role(h,m);t[status]+=1
            tokens.append(dict(literal_candidate=m[1],status=status,offset=m.start(),never_assigns_a_first_model_alone=True))
        if tokens:
            r.append(dict(word=e["word"],scope_ids=e["exact_archive_scopes"],article=e["canonical"],
                          proof_boundary=e["article_sha256"],nonredistributed_source_tokens=tokens))
    p=dict(archived_publisher_utterance_role_diagnostics=dict(t),
        compared_published_keyword_anchors=len(r),model_assignment_count=0,production_changed=False,
        output_sha256=dump(w/"tlfi-historical-source-role-audit.jsonl.gz",r))
    (w/"tlfi-historical-source-role-audit-receipt.json").write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","cache"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.cache)
