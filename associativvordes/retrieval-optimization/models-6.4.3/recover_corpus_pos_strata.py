"""Recover bounded lemma/POS source rows without asserting same-POS lexeme identity."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
import csv
from decimal import Decimal,ROUND_HALF_EVEN,ROUND_HALF_UP
import gzip
from hashlib import sha256
import io
import json
from pathlib import Path
from zipfile import ZipFile
from inventory_model_frequency_scopes import sql,digest,dump

PINS={"fr":"a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23",
      "es":"552d7503593f077397defa2114f1f3898a07ee76e86b2d54d7471014dc5c7ee2"}
SIDS={"fr":"fr/lexik.wikipedia.lemma.cleaned_ipm6.json","es":"es/lifcach_1.1_all.lemma.cleaned_ipm6.json"}
POS={"fr":{"noun":"NOUN","adj":"ADJ","verb":"VERB","adv":"ADV"},
     "es":{"noun":"N","adj":"AJ","verb":"V","adv":"ADV"}}
UNIT=Decimal(".000001")

def read_fr(path,wanted):
    with gzip.open(path,"rt",encoding="utf8",newline="") as z:
        t=csv.DictReader(z,delimiter="\t",quoting=csv.QUOTE_NONE)
        for x in t:
            if x["lemme"] in wanted:yield t.line_num,x["id_lemme"],x["lemme"],x["upos"],Decimal(x["freq_wikipedia"] or "0")
def read_es(path,wanted):
    with ZipFile(path) as z:
        m,=[name for name in z.namelist() if name.endswith(".csv")]
        with z.open(m) as f:
            t=csv.reader(io.TextIOWrapper(f,encoding="cp1252",newline=""))
            next(t); total=Decimal(next(t)[2].replace(",",""))
            if total!=451339902:raise ValueError("frequency denominator changed")
            for w,p,n,*_ in t:
                if w in wanted:yield t.line_num,f"{w}#{p}",w,p,Decimal(n.replace(",",""))*1_000_000/total

def run(work,membership,repo,fr,es):
    if (digest(fr),digest(es))!=(PINS["fr"],PINS["es"]):raise ValueError("raw corpus checksums differ")
    reader={"fr":read_fr,"es":read_es}; files={"fr":fr,"es":es}
    words=defaultdict(set); cases=[]
    with sql(membership) as d:
        for aid,f,l,w,lex,sense,p in d.execute("""SELECT x.archive_id,x.family,x.language,x.word,x.lexeme,x.sense,a.pos
              FROM development_archive_crosswalk x JOIN archive_evidence a ON a.id=x.archive_id
              WHERE x.language IN ('fr','es') AND x.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')
              AND a.archive_status='confirmed'"""):
            if p not in POS[l]:continue
            cases.append((aid,f,l,w,lex,sense,p));words[l].add(w)
    att=json.loads((repo/"frequency-stage-4.7/attestations.json").read_text())
    direct={(x["language"],x["lemma"],x["pos"]):x for x in att}
    for l,w,p in direct:words[l].add(w)
    rows=defaultdict(list); pins={}
    approved={}
    ranks={}
    for lang,path in files.items():
        sid=SIDS[lang];dest=repo/"frequency lists"/sid
        pins[sid]=digest(dest)
        for rank,items in json.loads(dest.read_text(),parse_float=Decimal).items():
            for w,n in items.items():
                if w in words[lang]:
                    if (lang,w) in approved:raise ValueError("multiple output IPMs for the same literal")
                    approved[lang,w]=Decimal(n);ranks[lang,w]=rank
        for ln,id,w,t,x in reader[lang](path,words[lang]):rows[lang,w].append((ln,id,t,x))
    prior=[]
    for (l,w,p),x in sorted(direct.items()):
        if x["sourceSHA256"]!=pins[SIDS[l]] or ranks[l,w]!=x["rank"]:raise ValueError("prior attestation stale")
        exact=[n for n in rows[l,w] if n[:3]==(x["locator"]["line"],x["locator"]["rawId"],p)]
        if len(exact)!=1 or x["provenance"]["rawSHA256"]!=PINS[l]:raise ValueError("prior raw position lost")
        v=exact[0][-1]
        if v.quantize(UNIT,rounding=ROUND_HALF_EVEN)!=Decimal(str(x["ipm"][0])) or v.quantize(UNIT)>approved[l,w]:
            raise ValueError("prior lexical allocation no longer agrees with corpus")
        prior.append(x)
    out=[];cnt=Counter()
    for aid,f,l,w,lex,sense,p in sorted(cases):
        a=rows[l,w]; pos=POS[l][p]; ref=approved.get((l,w));total=sum((r[3] for r in a),Decimal(0))
        pos_ipm=sum((r[3] for r in a if r[2]==pos),Decimal(0))
        same_pos=[(n,id,str(i)) for n,id,t,i in a if t==pos and i>0]
        if ref is None:why="no_published_exact_spelling_in_this_source"
        elif not a:why="no_literal_original_row_for_published_headword"
        elif total.quantize(UNIT,rounding=ROUND_HALF_UP)!=ref:why="original_pos_rows_do_not_reproduce_approved_aggregate"
        elif not same_pos:why="published_aggregate_matches_no_positive_requested_pos"
        elif not 0<pos_ipm<total:why="pos_rows_add_no_distinction_to_spelling_aggregate"
        else:why="narrower_pos_stratum_without_lexeme_identity"
        a_pos=float(pos_ipm) if why=="narrower_pos_stratum_without_lexeme_identity" else None
        cnt[l,why]+=1
        out.append({"archive_id":aid,"family":f,"language":l,"word":w,"lexeme_id":lex,"sense_id":sense,"target_pos":pos,
          "approved_source_id":SIDS[l],"approved_aggregate_ipm":str(ref) if ref is not None else None,
          "raw_pos_locators":same_pos,"source_status":why,"measured_stratum_ipm":a_pos,
          "standalone_lexeme_ipm_certified":False,"sense_ipm_certified":False,"changes_existing_frequency":False})
    receipt={"new_scope_cases":len(out),"verified_prior_positive_allocations":len(prior),
         "source_observations_by_language":[[l,s,n] for (l,s),n in sorted(cnt.items())],
         "original_sources":PINS,"published_sources":pins,"prior_allocation_sha":dump(work/"verified-prior-freq-attestations.jsonl.gz",prior),
         "scope_pos_observations_sha":dump(work/"corpus-pos-observations.jsonl.gz",out),"production_changed":False}
    (work/"corpus-pos-recovery-receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print({k:receipt[k] for k in ("new_scope_cases","verified_prior_positive_allocations","source_observations_by_language")},flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","membership","repo","fr","es"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.membership,a.repo,a.fr,a.es)
