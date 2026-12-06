"""Mass reconcile untyped RNC and ruWaC lexical head frequencies against originals."""
from argparse import ArgumentParser
from collections import Counter, defaultdict
from decimal import Decimal
from hashlib import sha256
import gzip
import json
import lzma
from pathlib import Path
import re
import sys

import pymorphy3
import pymorphy3_dicts_ru
from automatic_frequency import canon, digest, intersect, recalc, dbread
from recover_sharoff_ru_pos_strata import SOURCES,rounded_ipm

WIKI="98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da"
TYPES={"noun":"NOUN","verb":"INFN","adj":"ADJF","adv":"ADVB"}
def norm(x):return x.casefold().replace("ё","е")

def main(a):
    PRE=SOURCES[a.corpus]
    SID="ru/"+PRE["approved"]
    assert digest(a.native)==WIKI and digest(a.raw)==PRE["sha256"]
    c=dbread(a.index); old=dbread(a.owner)
    src={k:json.loads(p)["lock"] for k,p in c.execute("select id,payload from ipm_source where language='ru'")}
    cfg=json.loads(a.source_receipt.read_text())
    records=gzip.decompress(a.scoped_source.read_bytes())
    assert sha256(records).hexdigest()==cfg["sha256_decompressed_jsonl"]
    rr=cfg["sources"][a.corpus]
    assert rr["original_sha256"]==PRE["sha256"] and rr["approved_sha256"]==src[SID]["sha256"]
    profiles={i:json.loads(p) for i,p in c.execute("select id,payload from ipm_lexeme where language='ru'")}
    unique=Counter(norm(p["word"]) for p in profiles.values())
    approved=[]; stats=Counter()
    for q in map(json.loads,records.splitlines()):
        pos=q["grammatical_scope"]
        if (q["approved_source_id"],q["source_status"]) != (SID,"all_reconciled_frequency_at_requested_tag") or pos not in TYPES:
            continue
        if q["tag"]!=PRE["tags"][pos] or (a.corpus=="ruwac" and pos=="adj"):
            continue
        stats["original_source_candidates"]+=1
        i,w=q["lexeme_id"],q["word"]
        p=profiles.get(i)
        if not p or p["word"]!=w or unique[norm(w)]!=1 or p["conflicts"]:
            continue
        pt=Decimal(q["approved_exact_ipm"])
        if p["IPM"][SID]!=[0,float(pt)]:
            continue
        scope="et11:membership:"+q["archive_id"]
        actual=c.execute("select observed_ipm from ipm_spelling where source_id=? and language='ru' and word=?",(SID,w)).fetchone()
        if not actual or not actual[0] or pt!=Decimal(str(actual[0])):
            continue
        locked=c.execute("select 1 from binding where membership_id=?",(scope,)).fetchone()
        if not locked:
            continue
        if c.execute("select 1 from membership m left join residual r on r.id=m.id left join owner_model_resolution o on o.scope=m.id "
            "where m.lexeme_id=? and (r.protected=1 or o.scope is not null)",(i,)).fetchone():
            continue
        x,=old.execute("select payload from archival_diagnostic where id=?",(scope,)).fetchone()
        x=json.loads(x)
        assert [x["word"],x["lexeme_id"],x["sense_id"]]==[w,i,q["sense_id"]] and x["source_status"]=="confirmed"
        approved.append((q,x["gloss"],scope,pt))
    stats["untyped_exact_archive_candidates"]=len(approved)
    wanted={norm(q["word"]) for q,*_ in approved}; bins=defaultdict(list)
    with lzma.open(a.raw,"rt",encoding="utf-8") as f:
        for i,row in enumerate(f,1):
            t,n,*_=row.rstrip("\r\n").split("\t");w,_,tag=t.rpartition("_")
            if norm(w) in wanted:
                bins[norm(w)].append([i,w,tag,int(n)])
    assert i==rr["original_rows"]
    dp=Path(pymorphy3_dicts_ru.__file__).parent/"data"
    ld=json.loads(a.morphology_lock.read_text())
    assert ld["files"]=={p.name:digest(p) for p in sorted(dp.iterdir())}
    m=pymorphy3.MorphAnalyzer(path=str(dp))
    heads=defaultdict(list)
    rx=re.compile(br'^\{"word":\s*("(?:[^"\\]|\\.)*")')
    with gzip.open(a.native,"rb") as f:
        for line,b in enumerate(f,1):
            t=rx.match(b)
            if t and norm(json.loads(t[1])) not in wanted:continue
            rec=json.loads(b); w=rec.get("word") or rec.get("title","")
            if rec.get("lang_code")!="ru" or norm(w) not in wanted:continue
            senses=[(j,s["glosses"]) for j,s in enumerate(rec.get("senses",[]))
                     if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if senses:
                heads[norm(w)].append(dict(word=w,line=line,pos=rec["pos"],raw_line_sha256=sha256(b).hexdigest(),
                    source_sha256=WIKI,etymology_count=len(rec.get("etymology_texts",[])),
                    homonym_marker=bool(rec.get("etymology_number") or any("homonym" in s.get("tags",[]) for s in rec.get("senses",[]))),
                    exact_sense_slots=senses))
    selected={}
    for q,gloss,scope,point in approved:
        w,i=q["word"],q["lexeme_id"]
        d=heads[norm(w)]
        if len(d)!=1 or d[0]["pos"]!=q["grammatical_scope"] or d[0]["word"]!=w or d[0]["homonym_marker"] or d[0]["etymology_count"]!=1:
            stats["no_unique_frozen_adjective_head"]+=1; continue
        if not any(gloss.strip() in [x.strip() for x in g] for _,g in d[0]["exact_sense_slots"]):
            stats["archive_gloss_not_exact"]+=1; continue
        morphology=[x for x in m.parse(w) if x.is_known]
        expected=TYPES[q["grammatical_scope"]]
        if {(x.normal_form,x.tag.POS) for x in morphology}!={(w,expected)}:
            stats["no_independent_unique_adjective_lemma"]+=1; continue
        locus=bins[norm(w)]; pledge=[[n,w,g,f] for n,g,f in q["source_pos_rows"]]
        if len(locus)!=1 or locus!=pledge or rounded_ipm(locus[0][3],PRE["denominator"])!=point:
            stats["no_exact_case_and_pos_reconciliation"]+=1;continue
        row=dict(lexeme=i,language="ru",word=w,source=SID,raw_sha256=PRE["sha256"],source_sha256=rr["approved_sha256"],
            IPM=[float(point)]*2,raw_lines=locus,denominator=PRE["denominator"],dictionary=d[0],source_original_scope=scope,
            archive_gloss=gloss,open_corpora=dict(compiler="pymorphy3==2.0.6",package="pymorphy3-dicts-ru==2.4.417150.4580142",
              morphology_tags=sorted(set(str(x.tag) for x in morphology)),normal_form=w,POS=expected,dictionary_ledger="ru-opencorpora-dict-lock.json"),
            publisher=rr["original_asset"],scope="verified_lexeme_not_sense",sense_IPM_certified=False,
            archived_bindings=[dict(scope=s,sense_locator=t,family=f) for s,t,f in c.execute(
                "select m.id,m.sense_id,m.family from binding z join membership m on m.id=z.membership_id where m.lexeme_id=? order by m.id",(i,))],
            evidence_id="stage643-sharoff-remaining-exact:"+i+":"+SID)
        retained=selected.get(i)
        if not retained or row["source_original_scope"]<retained["source_original_scope"]:selected[i]=row
    raw="".join(canon(row)+"\n" for _,row in sorted(selected.items())).encode()
    a.out.write_bytes(gzip.compress(raw,mtime=0))
    stats["selected_exact_sharoff_lexemes"]=len(selected)
    result={**dict(stats),"source_rows":rr["original_rows"],"reviewed_raw_input_sha256":PRE["sha256"],"packet_sha256":digest(a.out)}
    a.out.with_suffix(".json").write_text(json.dumps(result,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(json.dumps(result,ensure_ascii=False,sort_keys=True))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("index","owner","source_receipt","scoped_source","raw","native","morphology_lock","out"):
        p.add_argument("--"+x.replace("_","-"),type=Path,required=True)
    p.add_argument("--corpus",choices=("rnc","ruwac"),required=True)
    main(p.parse_args())
