"""Use the MED's public modern headword index as a reference locator, never a reading match."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from html import unescape
from pathlib import Path
import json,re,unicodedata
from audit_remaining_earliest_source_paths import locked
from inventory_model_frequency_scopes import MEMBER_LOCK,digest,dump,sql

SRC="https://www-personal.umich.edu/~pfs/mec/med/modern_map.txt"
PUB="https://websites.umich.edu/~pfs/mec/med/"
PIN="ecb624960bc5addbceeb8402a6500b1fa25ae87721e60056a6870901bcbbc1bb"
ENTRY=re.compile(r"^\[(MED\d+(?:\.\d+)?)\] (.+?) --> (.*)$")
POS={"noun":"n.","verb":"v.","adj":"adj.","adv":"adv."}
def fold(s):return unicodedata.normalize("NFKC",unescape(s)).casefold().strip()
def run(w,table,member):
    if (digest(table),digest(member))!=(PIN,MEMBER_LOCK):raise ValueError("lookup table or scoped membership bytes changed")
    t=locked(w,"integrated-model-scope-evidence.jsonl.gz","integrated-model-scope-evidence-receipt.json","scope_sha256")
    b=locked(w,"stage643-exclusive-outstanding-evidence.jsonl.gz","stage643-exclusive-outstanding-evidence-receipt.json","output_sha256")
    needs={i for row in b.values() if row["language"]=="en" and row["first_actual_blocker"]=="earliest_model_documentation_needed" for i in row["scopes_awaiting_current_formative_proof"]}
    with sql(member) as c:
        gram={"et11:membership:"+i.rsplit(":",1)[-1]:pos for i,pos in c.execute("select id,pos from archive_evidence where language='en'")}
    idx=defaultdict(list); counts=Counter()
    with table.open(encoding="ascii") as h:
        for j,line in enumerate(h,1):
            a=ENTRY.fullmatch(line.strip())
            if not a:counts["other_rows"]+=1;continue
            edid, lhs, modern=a.groups()
            counts["published_loci"]+=1
            if not modern or "," not in lhs:continue
            headword,p=lhs.split(",",1)
            p=p.strip()
            if not headword.strip() or not p:continue
            p=next((k for k,v in POS.items() if p.startswith(v)),None)
            if p is None:continue
            idx[fold(modern),p].append((j,edid))
    allr=[]; matched=set(); unique=set()
    for i in sorted(needs):
        r=t[i];p=gram.get(i)
        rows=idx.get((fold(r["word"]),p),[])
        if not rows:continue
        matched.add(i)
        if len(rows)==1:unique.add(i)
        allr.append(dict(scope=i,language=r["language"],word=r["word"],exact_archive_POS=p,editorial_locator_ids=rows,
            independent_sense_and_formation_required=True,source_rows_are_not_redistributed=True))
    first=[set(x["scopes_awaiting_current_formative_proof"]) for x in b.values()
           if x["language"]=="en" and x["first_actual_blocker"]=="earliest_model_documentation_needed"]
    name="stage643-med-modern-index-exact-documentary-locators"
    output=dict(publisher=PUB,pinned_auxiliary_modern_map=SRC,source_sha256=PIN,source_parse_counts=dict(counts),
        English_scopes_to_confirm=len(needs),scopes_with_same_spelling_and_POS_fragment=len(matched),
        scopes_with_unique_mapped_source_ID=len(unique),groups_with_unique_locators_for_all_pending_scopes=sum(bool(g) and g<=unique for g in first),
        caveat="Publisher map is incomplete and concerns form/history, not equivalence of sense.",
        no_normative_approvals=True,source_text_not_redistributed=True,production_changed=False,output_sha256=dump(w/(name+".jsonl.gz"),allr))
    (w/(name+"-receipt.json")).write_text(json.dumps(output,indent=2,sort_keys=True)+"\n")
    print(output)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","table","member"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.table,a.member)
