"""Extend exact positive English token lower bounds from the reconciled original BNC documents."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from decimal import Decimal,ROUND_DOWN
from hashlib import sha256
from html import unescape
from pathlib import Path
from zipfile import ZipFile
import gzip,json,re
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verify_english_gcide_first_models import load
from audit_original_bnc_transformation import DEN,SID,PIN as RAW_PIN
from read_public_bnc_xml_tagged_profiles import PIN as XML_PIN,ATTR
from replay_bnc_spacy_lookups import round_ipm
from review_frequency_model_frontier import recalc

NATIVE_PIN="4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"
GRM={"ADJ":("adj","ADJ"),"N":("noun","SUBST"),"V":("verb","VERB")}
ALREADY={"distribution","extension","extensive","intention","mental","opposition"}
FRONTIER_POS={
 "final":"N","finalize":"V","finality":"N","audience":"N","tradition":"N","extraocular":"ADJ",
 "civic":"ADJ","civically":"ADV","periocular":"ADJ","formal":"ADJ","informal":"ADJ","temporary":"ADJ",
 "native":"ADJ","nativity":"N","transaction":"N","curiosity":"N","curious":"ADJ","flexible":"ADJ",
 "flexibility":"N","audition":"N","scripture":"N","aggression":"N","auditor":"N","animation":"N",
 "corporal":"ADJ","vivid":"ADJ","disposition":"N","regression":"N","curate":"N","negation":"N",
 "ferrous":"ADJ","sonorous":"ADJ","sonority":"N","pugnacious":"ADJ"}
GRM["ADV"]=("adv","ADV")
def frontier(w):
    prev=load(w,"stage643-exclusive-outstanding-evidence","output_sha256")
    wanted={s for a in prev if a["first_actual_blocker"]=="original_lexeme_frequency_unresolved"
            and a["language"]=="en" for s in a["scopes_awaiting_typed_frequency_proof"]}
    r={}
    for a in load(w,"integrated-model-scope-evidence","scope_sha256"):
        if a["scope"] not in wanted:continue
        if not a["documented_model"] or a["role"] not in {"member","representative"} or a["language"]!="en":
            raise ValueError("frontier target is not a documentary model scope")
        k=a["word"]
        if k in r:raise ValueError("same-word English scope collision; unresolved")
        r[k]=dict(archive_id=a["scope"],word=k,pos=FRONTIER_POS[k],family=a["family"],lexeme=a["lexeme"],sense=a["sense"],
            first_component=a["documented_first_component"],stable_model=a["documented_model"],
            reference=[a["evidence_locators"][0]["source"]],exact_lexical_gloss=a["gloss"])
    if len(r)!=len(wanted):raise ValueError("missing frontier candidate scope")
    return r

def normalize_gloss(x):
    return " ".join(re.findall(r"\w+",x.casefold()))

def run(w,base,repo,raw,xml,wheel,native,use_frontier=False,supplement=False):
    if (digest(base),digest(raw),digest(xml),digest(native))!=(BASE_LOCK,RAW_PIN,XML_PIN,NATIVE_PIN):raise ValueError("approved or current source drift")
    qs=load(w,"english-gcide-attested-first-models","output_sha256")
    lock=load(w,"bnc-all-lexical-word-identical-document-controls","output_sha256")
    docs=sorted(z["document"] for z in lock if z["fully_matching_word_multiset"])
    dfile=repo/"frequency-stage-4.7/source-lock.json"
    cfg={a["id"]:a for a in json.loads(dfile.read_text())["sources"]}
    sourcefile=repo/"frequency lists"/SID
    if digest(sourcefile)!=cfg[SID]["sha256"]:raise ValueError("BNC approved source drift")
    with ZipFile(wheel) as q:
        table=q.read("spacy_lookups_data/data/en_lemma_lookup.json.gz")
    if sha256(table).hexdigest()!="8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05":raise ValueError("wrong lookup revision")
    lem=json.loads(gzip.decompress(table))
    if use_frontier:
        W={a["word"]:a for a in load(w,"bnc-frozen-English-frequency-frontier-50","output_sha256")}
    elif supplement:
        qs=load(w,"english-gcide-supplementary-first-models","output_sha256")
        W={a["word"]:a|{"exact_lexical_gloss":a["exact_frozen_reading"]} for a in qs}
        if len(W)!=len(qs):raise ValueError("duplicate supplementary lexical head")
    else:W={a["word"]:a for a in qs if a["word"] not in ALREADY}
    require_gloss=use_frontier or supplement
    numbers={w:Decimal(x) for rr in json.loads(sourcefile.read_text(),parse_float=Decimal).values() for w,x in rr.items() if w in W}
    contributor=defaultdict(Counter)
    for s in raw.open(encoding="utf8"):
        a,n,*_=s.strip().split("\t"); h=lem.get(a,a)
        if h in W:contributor[h][a]+=int(n)
    relevant={w for w in W if numbers.get(w)==round_ipm(sum(contributor[w].values()))}
    txt=b"|".join(re.escape(w.encode()) for w in sorted(relevant))
    pw=re.compile(rb'<w\b[^>]*\bhw="(?:'+txt+rb')"[^>]*>[^<]*</w>',re.I)
    cnt=defaultdict(Counter);doc_counts=defaultdict(lambda:defaultdict(Counter))
    with ZipFile(xml) as z:
        for doc in docs:
            for m in pw.finditer(z.read(doc)):
                t=m[0]; head,word=t.split(b">",1);attrs={k.decode():v.decode() for k,v in ATTR.findall(head)}
                h=attrs.get("hw","").casefold();form=unescape(word[:-4].decode("utf8")).strip().casefold()
                if h not in relevant or form not in contributor[h] or attrs.get("pos")!=GRM[W[h]["pos"]][1] or attrs.get("c5")=="NP0":continue
                cnt[h][form]+=1;doc_counts[h][doc][form]+=1
    rt=set(cnt); p=re.compile(rb'"word"\s*:\s*"(?:'+b"|".join(map(lambda s:re.escape(s.encode()),sorted(rt)))+rb')"')
    doc_lexical=defaultdict(list)
    with gzip.open(native,"rb") as f:
        for k,b in enumerate(f,1):
            if not p.search(b):continue
            a=json.loads(b);wrd=a.get("word")
            if wrd not in rt or a.get("lang_code")!="en" or a.get("pos")!=GRM[W[wrd]["pos"]][0]:continue
            v=[n for n,x in enumerate(a.get("senses",())) if x.get("glosses") and not x.get("form_of") and not x.get("alt_of")]
            if v:
                gloss={normalize_gloss(y) for i in v for y in list(a["senses"][i].get("glosses",()))+list(a["senses"][i].get("raw_glosses",()))}
                doc_lexical[wrd].append(([k,sha256(b).hexdigest(),v],bool(require_gloss and normalize_gloss(W[wrd]["exact_lexical_gloss"]) in gloss)))
    if k!=1499161:raise ValueError("current lexical dictionary truncated")
    out=[];hold=Counter()
    with sql(base) as d:
        for h in sorted(W):
            a=W[h]
            if h not in relevant:hold["original_approved_wordform_total_does_not_match"]+=1;continue
            if h not in cnt:hold["no_approved_pos_tokens_in_exact_document_subset"]+=1;continue
            modern=doc_lexical[h]
            if len(modern)!=1:
                hold["other_or_missing_current_pos_homograph"]+=1;continue
            if require_gloss and not modern[0][1]:
                hold["exact_archived_gloss_not_seen_in_current_lexeme"]+=1;continue
            hits=cnt[h]
            if any(n>contributor[h][f] for f,n in hits.items()):raise ValueError("exact subset exceeds approved source form")
            lo=float((Decimal(sum(hits.values()))*1_000_000/DEN).quantize(Decimal(".000001"),rounding=ROUND_DOWN))
            blob,=d.execute("SELECT payload FROM spelling_frequency WHERE language='en' AND word=? AND mode='exact'",(h,)).fetchone()
            obs=[]
            for q in json.loads(blob)["observations"]:
                s=q["source"];hi=None if any(t["match"]!="exact" for t in q["hits"]) else q["upper_IPM"]
                if s==SID:
                    kept=[Decimal(str(t["ipm"])) for t in q["hits"] if t["spelling"]==h and t["match"]=="exact"]
                    if kept!=[numbers[h]]:raise ValueError("genuine positive subset not part of this frozen spelling")
                obs.append(dict(source=s,ipm=[lo if s==SID else 0,hi]))
            F,ipm=recalc(obs,cfg)
            out.append(dict(scope=a["archive_id"],language="en",family=a["family"],word=h,lexeme=a["lexeme"],sense=a["sense"],
                first_component=a["first_component"],model=a["stable_model"],F=F,weighted_ipm=ipm,ipm_by_source=obs,
                reference=["https://hdl.handle.net/20.500.14106/2554",a["reference"][0]],unique_current_lexical_POS_locus=modern[0][0],
                full_original_doc_word_inventory_required=True,lower_by_document=dict(doc_counts[h]),literal_typed_lower_count=sum(hits.values()),
                no_full_lexeme_or_specific_sense_IPM_asserted=True,representative=None,production_changed=False))
    output="bnc-original-frontier-additional-lexical-doc-floors" if use_frontier else "bnc-new-English-lexical-doc-lower-frequencies"
    if supplement:output="bnc-original-supplementary-gcide-floors"
    r=dict(later_English_lexeme_positive_doc_floors=len(out),document_count=len(docs),held_historical_word_scopes=dict(hold),
           exact_locked_reading_sha256=sha256(json.dumps(docs).encode()).hexdigest(),production_changed=False,
           output_sha256=dump(w/(output+".jsonl.gz"),out))
    (w/(output+"-receipt.json")).write_text(json.dumps(r,sort_keys=True,indent=2)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","raw","xml","wheel","native"):p.add_argument("--"+n,type=Path,required=True)
    modes=p.add_mutually_exclusive_group()
    modes.add_argument("--frontier",action="store_true")
    modes.add_argument("--supplement",action="store_true")
    a=p.parse_args();run(a.work,a.base,a.repo,a.raw,a.xml,a.wheel,a.native,a.frontier,a.supplement)
