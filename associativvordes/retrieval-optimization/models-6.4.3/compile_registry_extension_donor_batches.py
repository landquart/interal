"""Prioritize shared explicit donor lookups for the registry extension, without making decisions."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from pathlib import Path
import json,re,unicodedata
from inventory_stage643_exact_remaining_work import locked
from inventory_model_frequency_scopes import dump

LABEL="stage643-registry-extension-donor-batches"
QUEUE="stage643-development-registry-extension-rebind-queue"
NATIVE="archive-model-article-options"
OUTSTANDING="stage643-exclusive-outstanding-evidence"
CODE=re.compile(r"^[a-z]{2,3}(?:-[a-z]{3})?$")
HEAD=re.compile(r"^[^\W\d_]+(?:[- ][^\W\d_]+)*$",re.UNICODE)
OLD={"bor","lbor","der","inh","slbor","semi-learned borrowing","borrowed","learned borrowing"}
ETY={":bor",":lbor",":der",":inh",":slbor"}

def donor_templates(article, lang):
    for t in article.get("etymology_templates",[]):
        a=t.get("args",{})
        if a.get("1")!=lang:continue
        kind=t["name"]
        if kind in OLD:
            code,head=a.get("2"),a.get("3")
        elif kind=="ety" and a.get("2") in ETY and a.get("tree")=="1":
            code,_,head=str(a.get("3","")).partition(":")
        else:continue
        if not isinstance(code,str) or not CODE.fullmatch(code) or code==lang or not isinstance(head,str):continue
        head=unicodedata.normalize("NFC",head.strip()).casefold()
        if HEAD.fullmatch(head):yield code,head

def run(work,native):
    q={x["archived_scope"]:x for x in locked(work,QUEUE+".jsonl.gz",QUEUE+"-receipt.json","output_sha256")}
    groups={g["old_model"]:g for g in locked(work,OUTSTANDING+".jsonl.gz",OUTSTANDING+"-receipt.json","output_sha256")}
    for x in q.values():
        g=groups[x["archive_group"]]
        if (x["language"],x["family"],g["first_actual_blocker"])!=(g["language"],g["family"],"no_current_admissibility_proof"):
            raise ValueError("archive candidate is no longer an admissibility-first scope")
    batch=defaultdict(dict);seen_slots=Counter();seen_articles=set()
    for r in locked(native,NATIVE+".jsonl.gz","archive-model-article-receipt.json","uncompressed_sha256"):
        scope=r["archive_id"]
        if scope not in q:continue
        x=q[scope]
        if (x["family"],x["language"],x["word"],x["lexeme"],x["sense"])!=(r["family"],r["language"],r["word"],r["lexeme"],r["sense"]):
            raise ValueError("native options do not match registry identity")
        slots=defaultdict(list)
        for loc in x["normalized_native_locators"]:
            slots[tuple(loc["article"])].append(loc["slot"])
        for article in r["article_options"]:
            a=tuple(article[k] for k in ("pin","line","raw_sha256"))
            if a not in slots:continue
            seen_articles.add((scope,a))
            for lang,head in set(donor_templates(article,x["language"])):
                k=(x["family"],lang,head)
                z=batch[k].setdefault(scope,set())
                z.update((a[0],a[1],a[2],slot) for slot in slots[a])
                seen_slots[scope]+=len(slots[a])
    expected={(i,tuple(a["article"])) for i,x in q.items() for a in x["normalized_native_locators"]}
    if seen_articles!=expected:raise ValueError("exact article receipt does not account for all queued pointers")
    slots_by_group=defaultdict(set)
    for i,x in q.items():slots_by_group[x["archive_group"]].add(i)
    out=[]
    for (f,l,h),m in batch.items():
        rows=[]
        for i,v in m.items():
            x=q[i]
            rows.append(dict(scope=i,archive_group=x["archive_group"],word=x["word"],language=x["language"],
                             recipient_native_source_slots=sorted(v),distinct_source_slot_count=len(v)))
        full=sorted(g for g in {r["archive_group"] for r in rows} if slots_by_group[g].issubset(m))
        out.append(dict(family=f,candidate_donor_language=l,candidate_donor_lookup_title=h,
            recipients=sorted(rows,key=lambda y:(y["language"],y["word"],y["scope"])),
            distinct_recipient_languages=len({r["language"] for r in rows}),
            groups_where_all_remaining_slots_share_this_lookup_hint=full,recipient_senses_still_require_independent_review=True,
            same_donor_hint_is_not_a_formation_or_membership_decision=True))
    out.sort(key=lambda r:(-len(r["groups_where_all_remaining_slots_share_this_lookup_hint"]),-r["distinct_recipient_languages"],
                          -len(r["recipients"]), r["family"],r["candidate_donor_language"],r["candidate_donor_lookup_title"]))
    m=set(seen_slots)
    rc=dict(working_scope_count=len(q),scopes_with_any_explicit_donor_hint=len(m),scopes_without_explicit_donor_hint=len(q)-len(m),
        clusters=len(out),multi_language_clusters=sum(r["distinct_recipient_languages"]>=2 for r in out),
        clusters_reaching_multiple_complete_review_groups=sum(len(r["groups_where_all_remaining_slots_share_this_lookup_hint"])>=2 for r in out),
        normative_memberships_granted=0,formation_or_frequencies_granted=0,production_changed=False,
        output_sha256=dump(work/(LABEL+".jsonl.gz"),out))
    (work/(LABEL+"-receipt.json")).write_text(json.dumps(rc,indent=2,sort_keys=True)+"\n")
    print(rc)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","native"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args()
    run(a.work,a.native)
