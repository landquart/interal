"""Independent replay of every retained spelling frequency profile from 23 source files."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import unicodedata
from inventory_model_frequency_scopes import canonical,dump,sql,digest,BASE_LOCK

WEIGHT={"subtitles":.3,"normative":.3,"web":.3,"mixed":.1}
def norm(s):return unicodedata.normalize("NFC",s)
def broad(s):
    return "".join(c for c in unicodedata.normalize("NFD",norm(s).lower())
                   if not unicodedata.category(c).startswith("M"))

def score(ipm):
    return 100 if ipm is None else min(100,100*math.log1p(ipm)/math.log(301))

def same(a,b):
    return (a is None and b is None) or (isinstance(a,(int,float)) and isinstance(b,(int,float)) and math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12))

def verify(base,lockfile,root,out):
    if digest(base)!=BASE_LOCK:raise ValueError("wrong snapshot")
    lock=json.loads(lockfile.read_text())
    z=lock["sources"]; sources=defaultdict(list); wants=defaultdict(set); profiles={}
    with sql(base) as db:
        for l,w,p in db.execute("SELECT language,word,payload FROM spelling_frequency WHERE mode='exact' ORDER BY language,word"):
            profiles[l,w]=json.loads(p);wants[l].add(broad(w))
    saved={};pins={}
    for src in z:
        i,p,l=src["id"],root/src["id"],src["language"]
        byte=p.read_bytes()
        if len(byte)!=src["bytes"] or sha256(byte).hexdigest()!=src["sha256"]:raise ValueError(f"source changed: {i}")
        data=json.loads(byte);del byte
        if len(data)!=src["records"]:raise ValueError(f"source size changed: {i}")
        sources[l].append(src); hits=defaultdict(list)
        for rank,rows in data.items():
            if len(rows)!=1 or not rank.isdigit():raise ValueError("invalid frequency source rows")
            (raw,value),=rows.items()
            if not isinstance(value,(int,float)) or isinstance(value,bool) or not math.isfinite(value) or value<0:
                raise ValueError("invalid frequency in source")
            k=broad(raw)
            if k in wants[l]:hits[k].append((rank,raw,value))
        saved[i]=hits;pins[i]={"rows":len(data),"sha256":src["sha256"]}
        print(l,i,len(data),len(hits),flush=True)
    counters=Counter(); output=[]; mismatches=[]
    for (l,w),prior in profiles.items():
        details=[]; byCategory=defaultdict(list)
        past={x["source"]:x for x in prior["observations"]}
        if set(past)!={s["id"] for s in sources[l]}:raise ValueError("different source policy")
        for s in sources[l]:
            sid=s["id"]; values=sorted(saved[sid].get(broad(w),()))
            prior_line=past[sid]; mode=s["coverage"]
            if values!=sorted((x["rank"],x["spelling"],x["ipm"]) for x in prior_line["hits"]):
                mismatches.append([l,w,sid,"raw_matches_within_fold"])
            exact=[(rank,title,count) for rank,title,count in values if norm(title)==norm(w)]
            upper=math.fsum(x[2] for x in exact) if exact else 0 if mode=="full" else s.get("cutoffIpm") if mode=="truncated" else None
            if not same(upper,prior_line["upper_IPM"]):
                mismatches.append([l,w,sid,"raw_upper_ipm"])
            if exact:reason="exact_spelling_aggregate_present"
            elif values:reason="case_or_diacritic_spelling_only"
            elif mode=="full":reason="verified_absence_full_list"
            elif mode=="truncated":reason="absence_truncated_source"
            else:reason="absence_unknown_source_coverage"
            details.append({"source":sid,"coverage":mode,"reason":reason,"upper_ipm":upper,
                            "exact_rows":exact,"possible_spelling_variants":[x for x in values if x not in exact]})
            byCategory[s["category"]].append(upper);counters[l,reason]+=1
        weights=math.fsum(WEIGHT[c] for c in byCategory)
        weighted_upper=[];category_upper={}
        for c,values in byCategory.items():
            lo=0;hi=None if any(v is None for v in values) else math.fsum(values)/len(values)
            category_upper[c]=hi
            f=score(hi);weight=WEIGHT[c]/weights
            old=prior["categories"][c]
            if not (same(hi,old["averageIpm"][1]) and same(f,old["F"][1]) and same(weight,old["weight"])):
                mismatches.append([l,w,c,"category_arithmetic"])
            weighted_upper.append(weight*f)
        F=[0,min(100,math.fsum(weighted_upper))]
        if not same(F[1],prior["F"][1]):mismatches.append([l,w,"F","overall_arithmetic"])
        output.append({"language":l,"word":w,"observations":details,"F_spelling_bound":F,
          "category_average_upper_ipm":category_upper,"lexeme_identity_from_frequency":False,"sense_ipm_certified":False})
    rec={"profiles":len(profiles),"raw_sources":len(z),"raw_rows":sum(r["rows"] for r in pins.values()),
         "controls_by_language":[[l,s,n] for (l,s),n in sorted(counters.items())],
         "listed_source_verification":pins,"numeric_or_byte_comparison_mismatches":len(mismatches),
         "mismatch_examples":mismatches[:20],"F_formula_changed":False,"production_changed":False,
         "replay_sha256":dump(out/"raw-frequency-profiles-replayed.jsonl.gz",output)}
    (out/"raw-frequency-replay-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print("RESULT",json.dumps({k:rec[k] for k in ("profiles","raw_sources","raw_rows","numeric_or_byte_comparison_mismatches","mismatch_examples","replay_sha256")}),flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("base","lock","source-root","out"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();verify(a.base,a.lock,a.source_root,a.out)
