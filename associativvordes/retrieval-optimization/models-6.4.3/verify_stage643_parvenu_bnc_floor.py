"""Prove only the exact frozen literal BNC parvenu row; do not merge parvenus."""
from argparse import ArgumentParser
from decimal import Decimal, ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
import gzip,json,math,sqlite3
from integrate_stage643_development_ledger import cap_from_base
from scan_pos import digest,PINS

BASE="dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1"
MODEL="2b12187be0e2b34dee56003011ba8d622504e102e4d55fb3686b4d3e9d1b6415"
FREQ="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
NATIVE="4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"
CENSUS="df1e2adb187009740a6e75d26dac5c40390070a1b245cf8fa490bf438364a2f1"
SID="en/bnc-clean2.lemmatized_spacy_ipm6.json"
DEN=95796123
SCOPE="et11:membership:1005"
GLOSS="A person who has risen, climbed up, or has been promoted to a higher social class, especially through acquisition of wealth, privileges, or political authority but has not gained social acceptance by those within that new class."

def run(base,model,approved,native,census,out):
    if tuple(digest(p) for p in (base,model,approved,native,census))!=(BASE,MODEL,FREQ,NATIVE,CENSUS):
        raise ValueError("fixed archive or frequency evidence drift")
    r,=[q for q in json.loads(model.read_bytes())["records"] if q["scope"]==SCOPE]
    if r["gloss"]!=GLOSS or r["word"]!="parvenu":raise ValueError("unapproved archive")
    lexical=[]
    with gzip.open(native,"rb") as f:
        for i,b in enumerate(f,1):
            if b'"parvenu"' not in b:continue
            a=json.loads(b)
            if (a.get("word"),a.get("lang_code"),a.get("pos"))!=("parvenu","en","noun"):continue
            t=[(j,s["glosses"]) for j,s in enumerate(a["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if t:lexical.append((i,sha256(b).hexdigest(),t))
    if i!=1499161:raise ValueError("native dictionary census incomplete")
    expect=r["source"]
    if lexical!=[(expect["line"],expect["raw_sha256"],[(expect["slot"],[GLOSS])])]:
        raise ValueError("competing noun head or sense")
    c=json.loads(census.read_bytes())["parvenu"]
    if (not c["full_xml_forms_exactly_match_raw"]
        or c["full_xml_all_pos_counts"]!=[["SUBST","NN1","parvenu",11],["SUBST","NN2","parvenus",6]]
        or c["full_xml_typed_positive"]!={"parvenu":11,"parvenus":6}
        or c["complete_raw_wordform_contributors"]!={"parvenu":11,"parvenus":6}):
        raise ValueError("BNC wordform / noun POS census drift")
    q=json.loads(approved.read_bytes(),parse_float=Decimal)
    typed={w:(rank,ipm) for rank,v in q.items() for w,ipm in v.items() if w in ("parvenu","parvenus")}
    if typed!={"parvenu":("59058",Decimal("0.114827")),"parvenus":("72056",Decimal("0.062633"))}:
        raise ValueError("approved literal spellings are not kept separately")
    for w,n in (("parvenu",11),("parvenus",6)):
        if (Decimal(n)*1_000_000/DEN).quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)!=typed[w][1]:
            raise ValueError("approved literal spelling count does not reproduce")
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        x=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='en' and word='parvenu'",(SCOPE,)).fetchone()
        if not x or x[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(x[3])["gloss"]!=GLOSS:
            raise ValueError("wrong archive scope")
        n,=db.execute("select payload from spelling_frequency where language='en' and word='parvenu' and mode='exact'").fetchone()
        n=json.loads(n);nrm=n["categories"]["normative"]; ob,=[s for s in n["observations"] if s["source"]==SID];hit,=ob["hits"]
        if ([hit["rank"],hit["match"],hit["spelling"],Decimal(str(hit["ipm"]))]!=["59058","exact","parvenu",typed["parvenu"][1]]
            or nrm["sourceIds"]!=[SID] or not math.isclose(nrm["weight"],1/3,rel_tol=1e-12)):
            raise ValueError("quoting anything beyond approved literal spelling")
        L=float(typed["parvenu"][1])
        F=[nrm["weight"]*min(100,100*math.log1p(L)/math.log(301)),cap_from_base(n)]
    row={k:r[k] for k in ("scope","family","language","word","lexeme","sense")}
    row.update(model=r["documented_model"],first_component=r["documented_first_component"],F=F,typed_corpus_ipm=str(typed["parvenu"][1]),
               source=SID,source_sha256=FREQ,exact_raw_bnc_spelling_tokens=11,raw_pos="SUBST",rank="59058",
               original_loci=[[11,"SUBST","NN1","parvenu",str(typed["parvenu"][1])]],
               excluded_plural_tokens=6,plural_published_separately=True,lexical_head=dict(line=expect["line"],pos="noun",raw_sha256=expect["raw_sha256"],edition_sha256=NATIVE),
               frequency_is_lemma_not_specific_sense=True,working_only=True)
    metadata=dict(rows=[row],model_packet_pins={model.name:MODEL},source_url="https://hdl.handle.net/20.500.14106/2554",
        census_sha256=CENSUS,source_pins=PINS,normative_weight=1/3,normalizer=DEN,production_changed=False,
        global_representative_certified=False,applied_to_experimental_registry=False,checked_source_token_counts_only=True)
    out.write_text(json.dumps(metadata,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print(F)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("base","model","approved","native","census","out"):p.add_argument("--"+x,type=Path,required=True)
    run(**vars(p.parse_args()))
