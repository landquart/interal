"""Discover direct documented formations on prior family bases without suffix guessing."""
from argparse import ArgumentParser
import bz2
from collections import Counter,defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
import unicodedata as U
from zipfile import ZipFile
from inventory_model_frequency_scopes import sql,dump

POS={"n":"noun","noun":"noun","a":"adj","adj":"adj","adjective":"adj","v":"verb","verb":"verb","adv":"adv"}
PROJECT={"en":"eng","de":"deu","fr":"fra","es":"esp","it":"ita","ru":"rus"}
def nfc(w):return U.normalize("NFC",w)
def normal(s):return " ".join(re.findall(r"\w+",nfc(s).casefold()))
def readings(a):
    return [x for x in a["reading_slots"] if x["glosses"] and not x["alt_of"] and not x["form_of"]]

def derive(t,l,base):
    name=t.get("name");a=t.get("args",{})
    if a.get("1")!=l:return
    def simple(n):return a.get(f"lang{n-1}",l)==l and a.get(str(n))
    if name=="suffix" and simple(2)==base and simple(3) and not any(a.get(str(n)) for n in range(4,10)):
        other=simple(3)
        if other.startswith("-") and not other.endswith("-"):yield "suffix",other
    elif name=="prefix" and simple(3)==base and simple(2) and not any(a.get(str(n)) for n in range(4,10)):
        other=simple(2)
        if other.endswith("-") and not other.startswith("-"):yield "prefix",other
    elif name in {"compound","com+","compound+"} and simple(2) and simple(3) and not any(a.get(str(n)) for n in range(4,10)):
        if base==simple(2) and simple(3)!=base:yield "compound_component",simple(3)
        if base==simple(3) and simple(2)!=base:yield "compound_component",simple(2)
    elif name in {"af","affix"} and simple(2) and simple(3) and not any(a.get(str(n)) for n in range(4,10)):
        if base==simple(2) and simple(3).startswith("-") and not simple(3).endswith("-"):yield "suffix",simple(3)
        if base==simple(3) and simple(2).endswith("-") and not simple(2).startswith("-"):yield "prefix",simple(2)

def run(work,base,member,glemm):
    b=gzip.decompress((work/"archive-model-article-options.jsonl.gz").read_bytes())
    pin=json.loads((work/"archive-model-article-receipt.json").read_text())
    if sha256(b).hexdigest()!=pin["uncompressed_sha256"]:raise ValueError("source model scope list changed")
    source=gzip.decompress((work/"model-target-and-base-source-articles.jsonl.gz").read_bytes())
    if sha256(source).hexdigest()!=pin["source_word_articles_sha256"]:raise ValueError("source model article bytes changed")
    articles=defaultdict(list)
    for a in map(json.loads,source.splitlines()):articles[a["language"],a["word"]].append(a)
    with sql(base) as d,sql(member) as e:
        profile={i:json.loads(p) for i,p in d.execute("SELECT id,payload FROM archival_diagnostic")}
        review={i:(pos,st,json.loads(p)) for i,pos,st,p in e.execute("SELECT id,pos,archive_status,document_json FROM archive_evidence")}
    forward=defaultdict(list);targets=set();stats=Counter();out=[]
    for a in map(json.loads,b.splitlines()):
        l,w,f=a["language"],a["word"],a["family"]
        i,n=a["archive_id"],a["archive_id"].split(":")[-1]
        info=review.get(n); archive=profile[i]
        if not info:
            status="no_original_archival_text_for_exact_scope"
        elif info[1]!="confirmed":
            status="archive_reading_not_documented_positive"
        else:
            p=POS.get(info[0].lower());matched=[]
            for ar in a["article_options"]:
                if ar["pos"]!=p:continue
                for s in readings(ar):
                    gloss=normal(info[2]["sense"])
                    if gloss and gloss in {normal(x) for x in s["glosses"]}:
                         matched.append((ar,s))
            if len(matched)!=1:status="no_unique_exact_archive_gloss_binding"
            else:
                ar,s=matched[0];matches=[]
                for b0 in a["registered_bases"]:
                    bw=b0["word"];key=b0["id"].split(":")[-1]
                    br=review.get(key)
                    if not br or br[1]!="confirmed" or bw==w:continue
                    exact=[]
                    for br0 in articles[l,bw]:
                        if br0["pos"]!=POS.get(br[0].lower()):continue
                        gloss=normal(br[2]["sense"])
                        for ss in readings(br0):
                            if gloss and gloss in {normal(g) for g in ss["glosses"]}:exact.append((br0,ss))
                    if len(exact)!=1:continue
                    for j,t in enumerate(ar["etymology_templates"]):
                        for kind,component in derive(t,l,bw):
                            z,x=exact[0]
                            matches.append({"base_id":b0["id"],"base_lexeme":b0["lexeme"],"base_sense":b0["sense"],"base_word":bw,
                                "base_source":[z["pin"],z["line"],x["slot"],z["raw_sha256"]],
                                "target_source":[ar["pin"],ar["line"],s["slot"],ar["raw_sha256"]],
                                "formation":[kind,component],"template_slot":j})
                candidates={(m["base_id"],tuple(m["formation"])) for m in matches}
                if len(candidates)==1:
                    m=matches[0];k=(l,nfc(m["base_word"]).casefold(),nfc(w).casefold())
                    targets.add(k)
                    forward[k].append({"model_id":a["archive_model_id"],"family":f,"language":l,"word":w,
                                       "archive_id":i,"lexeme":a["lexeme"],"sense":a["sense"],"proof":m})
                    status="direct_dated_formation_bound_to_archive_base_and_target"
                elif len(candidates)>1:status="competing_direct_formation_analyses"
                else:status="no_explicit_direct_first_formation_from_certified_base"
        out.append({"archive_id":i,"archive_model_id":a["archive_model_id"],"family":f,"language":l,"word":w,"source_route_state":status})
        stats[l,status]+=1
    witnesses=defaultdict(list);pinned={}
    with ZipFile(glemm) as z:
        for l,code in PROJECT.items():
            n=f"GLeMM/{code}/defs.tsv.bz2";raw=z.read(n);pinned[n]=sha256(raw).hexdigest()
            for line,v in enumerate(bz2.decompress(raw).splitlines(keepends=True),1):
                fields=v.decode().rstrip("\n\r").split("\t")
                if len(fields)!=9:continue
                k=(l,nfc(fields[0]).casefold(),nfc(fields[2]).casefold())
                if k in targets and normal(fields[0]) in normal(fields[-1]).split(" "):
                    witnesses[k].append({"source":n,"line":line,"raw_sha256":sha256(v).hexdigest()})
    direct=[]
    for k,aa in sorted(forward.items()):
        for x in aa:direct.append({**x,"independent_morphology":witnesses[k],"model_pool_complete":False,"representative_selected":False})
    report={"archive_scopes":len(out),"by_language_and_route":[[l,s,n] for (l,s),n in sorted(stats.items())],
       "direct_first_formation_scopes":len(direct),"direct_with_additional_morphology":sum(bool(x["independent_morphology"]) for x in direct),
       "glemm_source_pins":pinned,"all_scopes_sha256":dump(work/"archive-model-direct-route-audit.jsonl.gz",out),
       "documented_routes_sha256":dump(work/"archive-first-model-formations.jsonl.gz",direct),"production_changed":False}
    (work/"archive-first-formation-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in report.items() if k not in ("glemm_source_pins","by_language_and_route")},flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","member","glemm"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.member,a.glemm)
