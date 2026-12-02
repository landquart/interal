"""Use two lexical sources without replacing exact sense IDs or the historical path."""
from argparse import ArgumentParser
import bz2
from collections import Counter,defaultdict
from hashlib import sha256
import gzip
import json
from pathlib import Path
import re
from zipfile import ZipFile
from inventory_model_frequency_scopes import sql,dump
from bind_direct_archive_formations import derive,PROJECT,POS,nfc,normal,readings
from model_frequency_proof_gate import current_template_status

G_POS={"N":"noun","V":"verb","A":"adj","R":"adv"}
def only_pos(articles,pos):
    a=[x for x in articles if x["pos"]==pos and readings(x)]
    return a[0] if len(a)==1 else None

def run(work,member,glemm):
    raw=gzip.decompress((work/"model-target-and-base-source-articles.jsonl.gz").read_bytes())
    pin=json.loads((work/"archive-model-article-receipt.json").read_text())
    if sha256(raw).hexdigest()!=pin["source_word_articles_sha256"]:raise ValueError("wrong raw dictionary receipts")
    ar=defaultdict(list)
    for a in map(json.loads,raw.splitlines()):ar[a["language"],a["word"]].append(a)
    data=gzip.decompress((work/"archive-model-article-options.jsonl.gz").read_bytes())
    if sha256(data).hexdigest()!=pin["uncompressed_sha256"]:raise ValueError("wrong model archive scopes")
    with sql(member) as db:
        docs={i:(p,s) for i,p,s in db.execute("SELECT id,pos,archive_status FROM archive_evidence")}
        stable={i for (i,) in db.execute("""SELECT archive_id FROM development_archive_crosswalk WHERE linkage IN
                     ('exact_archival_scope','exact_archival_scope_with_editorial_note')""")}
    candidates=defaultdict(list);states=Counter();pre=set()
    for r in map(json.loads,data.splitlines()):
        f,l,w=(r[k] for k in ("family","language","word")); id=r["archive_id"];i=id.split(":")[-1];p=docs.get(i)
        if not p or p[1]!="confirmed" or i not in stable:
            states[l,"archival_scope_not_stably_bound"]+=1;continue
        p=POS.get(p[0].lower());a=only_pos(r["article_options"],p)
        if not a:states[l,"target_article_or_pos_identity_not_unique"]+=1;continue
        vals=[]
        for k,s in enumerate(a["etymology_templates"]):
            for b in r["registered_bases"]:
                bw=b["word"]
                if bw==w:continue
                j=b["id"].split(":")[-1];prior=docs.get(j)
                if not prior or prior[1]!="confirmed" or j not in stable:continue
                bp=POS.get(prior[0].lower()); base=only_pos(ar[l,bw],bp)
                if not base:continue
                for typ,component in derive(s,l,bw):
                    vals.append({"base_word":bw,"base_scope":b["id"],"base_pos":bp,
                                 "base_source":[base["pin"],base["line"],base["raw_sha256"]],
                                 "target_source":[a["pin"],a["line"],a["raw_sha256"]],
                                 "target_lexical_slots":[x["slot"] for x in readings(a)],
                                 "template_slot":k,"type":typ,"component":component})
        if not vals:states[l,"no_explicit_direct_current_formation"]+=1;continue
        distinct={(v["base_scope"],v["type"],v["component"]) for v in vals}
        if len(distinct)!=1:states[l,"contradictory_current_component_or_base"]+=1;continue
        v=vals[0];key=(l,nfc(v["base_word"]).casefold(),v["base_pos"],nfc(w).casefold(),p)
        if current_template_status(a.get("etymology_text",""),True,False)=="modern_reanalysis_needs_historical_branch":
            states[l,"current_equivalence_must_not_override_old_chain"]+=1;continue
        candidates[key].append({"family":f,"language":l,"word":w,"original_model":r["archive_model_id"],
                                "archive_id":id,"lexeme":r["lexeme"],"sense":r["sense"],"structural_proof":v})
        pre.add(id)
    g=defaultdict(list);models=[]
    with ZipFile(glemm) as z:
        for l,c in PROJECT.items():
            membername=f"GLeMM/{c}/defs.tsv.bz2";raw=z.read(membername)
            for j,rr in enumerate(bz2.decompress(raw).splitlines(keepends=True),1):
                a=rr.decode().rstrip("\n\r").split("\t")
                if len(a)!=9:continue
                key=(l,nfc(a[0]).casefold(),G_POS.get(a[1]),nfc(a[2]).casefold(),G_POS.get(a[3]))
                if key not in candidates:continue
                if not re.search(r"(?<!\w)"+re.escape(normal(a[0]))+r"(?!\w)",normal(a[-1])):continue
                g[key].append({"file":membername,"line":j,"raw_sha256":sha256(rr).hexdigest()})
    for k,vs in sorted(candidates.items()):
        for v in vs:
            tag="two_sources_for_same_formation_requires_earliest_chain_and_scope" if g[k] else "dictionary_step_only"
            states[k[0],tag]+=1
            v.update({"raw_independent_morphology":g[k],"outcome":tag,
                "published_model_assigned":False,"selected_representative":False})
            models.append(v)
    report={"scope":len(data.splitlines()),"explicit_direct_pos_scopes":len(pre),
       "two_source_scopes":sum(bool(x["raw_independent_morphology"]) for x in models),
       "outcomes_by_language":[[l,s,n] for (l,s),n in sorted(states.items())],
       "sha256":dump(work/"corroborated-archive-formations.jsonl.gz",models),"production_changed":False}
    if sum(states.values())!=len(data.splitlines()):raise ValueError("scope omitted")
    (work/"corroborated-archive-formations-receipt.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","member","glemm"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.member,a.glemm)
