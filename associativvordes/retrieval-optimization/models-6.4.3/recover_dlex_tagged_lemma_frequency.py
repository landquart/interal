"""Recover exact case-sensitive German lemma/POS counts from the pinned dlexDB release."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv
from decimal import Decimal,ROUND_HALF_UP
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import digest,sql,dump

LEMMA_SHA="62d06b766e3c7e890fd9d497fdc7b91608846bc86404f5c3eca8da4283d40fe2"
DOI="https://zenodo.org/records/15097664"
FILE="dlex/data/typposlem.tsv"
N=122322977
UNIT=Decimal(".000001")
SID="de/dlexdb.lemma.cleaned_ipm6.json"
TYPE={"noun":{"nn"},"adj":{"adja","adjd"},"verb":{"vvfin","vvinf","vvizu","vvimp","vvpp","vafin","vainf","vaimp","vapp","vmfin","vminf","vmpp"},"adv":{"adv"}}

def scan(work,base,member,archive,lemma,version):
    work.mkdir(parents=True,exist_ok=True)
    crc,length,url={1:(0xbf20e660,1593449371,DOI),2:(0x4a166c25,4582863509,"https://zenodo.org/records/15264903")}[version]
    if digest(lemma)!=LEMMA_SHA:raise ValueError("wrong lem.tsv")
    wanted=set();pos_scope=[]
    with sql(base) as db,sql(member) as d:
        wanted.update(w for (w,) in db.execute("SELECT word FROM spelling_frequency WHERE language='de'"))
        for i,f,l,w,x,s,p in d.execute("""SELECT a.id,c.family,c.language,c.word,c.lexeme,c.sense,a.pos
              FROM development_archive_crosswalk c JOIN archive_evidence a ON a.id=c.archive_id
              WHERE c.language='de' AND c.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
              AND a.archive_status='confirmed'"""):
            if p in TYPE:pos_scope.append((i,f,w,x,s,p));wanted.add(w)
        raw_profiles={w:json.loads(p) for w,p in db.execute("SELECT word,payload FROM spelling_frequency WHERE language='de' AND mode='exact'")}
    casekeys={w.lower() for w in wanted}
    scope_names=set(wanted)
    lem={}
    with lemma.open(encoding="utf-8-sig",newline="") as f:
        for i,q in enumerate(csv.DictReader(f,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            w=q["lem_cit"]
            if w.lower() not in casekeys:continue
            if w in lem:raise ValueError("non-unique original literal lemma")
            count=int(q["lem_freq_abs"])
            if abs(float(q["lem_freq_nor"])-float(count)*1e6/N)>1e-6:raise ValueError("original denominator differs")
            lem[w]=(count,i);scope_names.add(w)
    sought={w.encode() for w in scope_names}
    tags=defaultdict(Counter); refs=defaultdict(list)
    source_hash=sha256()
    with ZipFile(archive) as z:
        entry=z.getinfo(FILE)
        if entry.CRC!=crc or entry.file_size!=length:raise ValueError("wrong dlex release")
        with z.open(entry) as f:
            for i,line in enumerate(f,1):
                source_hash.update(line)
                # Includes all numeric columns in the digest; only the first fields
                # are needed to identify orthography, POS, lemma and type count.
                x=line.split(b"\t",9)
                if len(x)<9:raise ValueError("unexpected dlex type record")
                if i==1 and x[7].endswith(b"_freq_abs"):continue
                lemma_key=x[3]
                if lemma_key not in sought:continue
                try:
                    cnt=int(x[7]);ipm=float(x[8]);tag=x[2].lower().decode("ascii")
                except ValueError as e:raise ValueError(f"raw lemma/POS record {i}: bad numeric field") from e
                if abs(ipm-cnt*1e6/N)>1e-6:raise ValueError(f"typed raw record {i} denominator mismatch")
                w=lemma_key.decode();tags[w][tag]+=cnt
                refs[w].append((i,x[0].decode(),tag,cnt))
                if i%100000==0:print("processed",i,flush=True)
    type_count=i
    verified={w for w,(cnt,n) in lem.items() if sum(tags[w].values())==cnt}
    reasons=Counter();out=[]
    for i,f,w,x,s,pos in sorted(pos_scope):
        raw=lem.get(w); rt=tags[w];count=sum(rt[t] for t in TYPE[pos])
        f_old=next((o for o in raw_profiles.get(w,{}).get("observations",[]) if o["source"]==SID),None)
        approved_normalized=next((v["ipm"] for v in f_old["hits"] if v["spelling"].lower()==w.lower()),None) if f_old else None
        expected=str((Decimal(count)*1_000_000/N).quantize(UNIT,rounding=ROUND_HALF_UP)) if count else None
        if not raw:reason="exact_case_sensitive_lemma_not_attested"
        elif w not in verified:reason="typed_sum_does_not_reproduce_exact_original_lemma"
        elif not count:reason="exact_lemma_has_no_positive_requested_pos"
        elif count==raw[0]:reason="verified_exact_case_lemma_all_counts_in_requested_pos"
        else:reason="verified_exact_case_with_narrower_requested_pos"
        reasons[reason]+=1
        out.append({"archive_id":i,"family":f,"language":"de","word":w,"lexeme_id":x,"sense_id":s,
                    "requested_pos":pos,"published_spellings_only_ipm":approved_normalized,
                    "raw_original_lemma_line":raw[1] if raw else None,
                    "raw_counts_match_lemma_total":w in verified,
                    "raw_frequency_count_by_pos":dict(rt),
                    "raw_selected_pos_ipm":expected if w in verified else None,
                    "source_locators":[v for v in refs[w] if v[2] in TYPE[pos]],
                    "condition":reason,"no_same_pos_homograph_identity_grant":True,
                    "assigned_sense_ipm":False,"production_changed":False})
    rec={"lemma_file_sha256":LEMMA_SHA,"type_file_sha256":source_hash.hexdigest(),"release":url,"release_version":version,
         "typed_file_bytes":length,"total_typed_rows":type_count,
         "exact_case_requests":len(scope_names),"matching_raw_lemma_and_typed_rows":len(verified),
         "archive_scope_rows":len(out),"by_reconciliation":dict(reasons),
         "sha256":dump(work/"dlex-tagged-lemma-pos-scopes.jsonl.gz",out),"production_changed":False}
    (work/"dlex-tagged-lemma-pos-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","archive","lemma"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--version",type=int,choices=(1,2),default=1)
    a=p.parse_args();scan(a.work,a.base,a.member,a.archive,a.lemma,a.version)
