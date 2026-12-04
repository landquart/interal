"""Use only manually disambiguated, exactly linked, typed original BNC witnesses."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from decimal import Decimal,ROUND_DOWN,ROUND_HALF_UP
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile
from html import unescape
import gzip,json,math,sqlite3
from integrate_stage643_development_ledger import cap_from_base
from scan_pos import digest,PINS,ATTR
from verify_stage643_parvenu_bnc_floor import BASE,MODEL,FREQ,NATIVE,SID,DEN

CENSUS="df1e2adb187009740a6e75d26dac5c40390070a1b245cf8fa490bf438364a2f1"
LINKS="adde3ef7285a97af3856d31d568ecf8ff377345ca3d5066ffed3e302a5698d46"
GUARDS="e88f212e3810eb06faa7ecec603e543ccadb358565cda40825ea15e9e540665f"
CASES={
 "provenance":("et11:membership:1007","SUBST","noun",(212,12),3,"Place or source of origin."),
 "revoke":("et11:membership:12677","VERB","verb",(123,173,11,38),6,"To cancel or invalidate by withdrawing or reversing.")}
def scale(n,r):return (Decimal(n)*1_000_000/DEN).quantize(Decimal(".000001"),rounding=r)
def run(base,model,approved,native,xml,census,linked,guards,out):
    expected=(BASE,MODEL,FREQ,NATIVE,PINS["xml"],CENSUS,LINKS,GUARDS)
    if tuple(digest(p) for p in (base,model,approved,native,xml,census,linked,guards))!=expected:
        raise ValueError("fixed archive or frequency evidence drift")
    f={r["word"]:r for r in json.loads(model.read_bytes())["records"] if r["scope"] in {a[0] for a in CASES.values()}}
    link=json.loads(linked.read_bytes()); c=json.loads(census.read_bytes()); a=json.loads(approved.read_bytes(),parse_float=Decimal)
    evidence=defaultdict(list); seen=set()
    with ZipFile(xml) as z:
        for record in guards.read_text().splitlines():
            w,d,form,off,p,end,h,why=record.split("\t");off,p,end=map(int,(off,p,end))
            if (d,off) in seen:raise ValueError("duplicate exact token")
            seen.add((d,off)); entries=[x for x in link[w] if x[:2]==[d,form] and off in x[5]]
            entry,=entries; b=z.read(d)
            if not (p<=off<=end and b[p:p+3]==b"<s " and b[end:end+4]==b"</s>" and sha256(b[p:end+4]).hexdigest()==h):
                raise ValueError("particular lexical context drift")
            q=b.find(b">",off); stop=b.find(b"</w>",q)
            tags={k.decode():v.decode() for k,v in ATTR.findall(b[off:q])}
            if ((tags.get("hw","").casefold(),tags.get("pos"),unescape(b[q+1:stop].decode()).strip().casefold())!=(w,CASES[w][1],form)
                or tags.get("c5")=="NP0" or stop>end):
                raise ValueError("token not attested within expected lexical context")
            evidence[w].append(dict(document=d,literal_form=form,byte_offset=off,source_wordform_line=entry[2],
                    exact_legacy_xml_count_in_doc=entry[3],pos=CASES[w][1],context_sha256=h,manual_reason=why))
    heads=defaultdict(list)
    with gzip.open(native,"rb") as fh:
        for i,b in enumerate(fh,1):
            if b'"revoke"' not in b and b'"provenance"' not in b:continue
            n=json.loads(b); w=n.get("word")
            if w not in CASES or (n["lang_code"],n["pos"])!=("en",CASES[w][2]):continue
            ss=[(j,s["glosses"]) for j,s in enumerate(n["senses"]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if ss:heads[w].append((i,sha256(b).hexdigest(),ss))
    if i!=1499161:raise ValueError("native dictionary census incomplete")
    outrows=[]
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for w,(scope,tag,pos,counts,n,gloss) in CASES.items():
            r=f[w]; ref=r["source"]; v=evidence[w]; cov=c[w]["complete_raw_wordform_contributors"]
            if len(v)!=n or tuple(cov.values())!=counts or any(j>cov[k] for k,j in Counter(p["literal_form"] for p in v).items()):
                raise ValueError("unsafe subset or source contributions changed")
            row,=heads[w]
            if ((row[0],row[1])!=(ref["line"],ref["raw_sha256"]) or (ref["slot"],[gloss]) not in row[2] or len(row[2])<2
                or (r["scope"],r["gloss"])!=(scope,gloss)):
                raise ValueError("exact archived reading or same-POS contrast changed")
            t=db.execute("select family,lexeme_id,sense_id,payload from archival_diagnostic where id=? and split='development' and status='derivative_working_only' and language='en' and word=?",(scope,w)).fetchone()
            if not t or t[:3]!=(r["family"],r["lexeme"],r["sense"]) or json.loads(t[3])["gloss"]!=gloss:
                raise ValueError("wrong archive scope")
            rank,ipm=[(k,d[w]) for k,d in a.items() if w in d][0]
            if ipm!=sum(scale(c,ROUND_HALF_UP) for c in cov.values()) or not 0<scale(n,ROUND_DOWN)<=ipm:
                raise ValueError("raw contribution fails approved source count")
            q,=db.execute("select payload from spelling_frequency where language='en' and word=? and mode='exact'",(w,)).fetchone()
            q=json.loads(q); rm=q["categories"]["normative"]; ob,=[s for s in q["observations"] if s["source"]==SID]; hit,=ob["hits"]
            if ([hit["rank"],hit["match"],hit["spelling"],Decimal(str(hit["ipm"]))]!=[rank,"exact",w,ipm]
                or rm["sourceIds"]!=[SID] or not math.isclose(rm["weight"],1/3,rel_tol=1e-12)):
                raise ValueError("frozen normative spelling provenance changed")
            lo=scale(n,ROUND_DOWN)
            F=[rm["weight"]*min(100,100*math.log1p(float(lo))/math.log(301)),cap_from_base(q)]
            if not 0<F[0]<=F[1]<=100:raise ValueError("invalid F interval")
            outrows.append(dict(scope=scope,family=r["family"],language="en",word=w,lexeme=r["lexeme"],sense=r["sense"],
                  model=r["documented_model"],first_component=r["documented_first_component"],F=F,typed_corpus_ipm=str(lo),
                  source=SID,source_sha256=FREQ,exact_context_guarded_tokens=n,original_loci=v,
                  approved_raw_wordform_contributors=[[k,c,str(scale(c,ROUND_HALF_UP))] for k,c in cov.items()],
                  archived_reading_guarded_lower_bound_not_frequency=True,frequency_is_lemma_not_specific_sense=True,working_only=True))
    packet=dict(rows=outrows,model_packet_pins={model.name:MODEL},source_url="https://hdl.handle.net/20.500.14106/2554",
        census_sha256=CENSUS,linked_sha256=LINKS,guard_sha256=GUARDS,source_pins=PINS,normative_weight=1/3,normalizer=DEN,
        production_changed=False,global_representative_certified=False,applied_to_experimental_registry=False)
    out.write_text(json.dumps(packet,sort_keys=True,ensure_ascii=False,indent=2)+"\n")
    print([(a["word"],a["F"]) for a in outrows])
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("base","model","approved","native","xml","census","linked","guards","out"):p.add_argument("--"+x,type=Path,required=True)
    run(**vars(p.parse_args()))
