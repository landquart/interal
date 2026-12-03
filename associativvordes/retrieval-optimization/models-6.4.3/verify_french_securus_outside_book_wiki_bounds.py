"""Prove two observed outside lexical frequency floors without expanding normative membership."""
from argparse import ArgumentParser
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
from lxml import html
import csv,gzip,json
from audit_mlw_bookmarked_exact_donors import ED,ROOT
from inventory_model_frequency_scopes import digest,dump
from recover_corpus_pos_strata import read_fr,PINS,SIDS
from review_frequency_model_frontier import recalc
from verify_english_gcide_first_models import load

PID="stage643:model:cur:fr:prefix:apart:se"
INC="et11:membership:3358"
BOOK="fr/lexique383.livres.lemma.cleaned_ipm6.json"
BOOKPIN="637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
S={
 "sûr":("ADJ","adj","fr-sur.html","1a5847f2787491a76c2df44df924e195451cc3fb8b097118545f519892aa6ee7","https://www.cnrtl.fr/etymologie/s%C3%BBr",
        ("Du lat. securus", "comp. de sē", "cura"),"The original editor names securus as the same adjective's ancestor; do not count unaccented sur."),
 "assurer":("VER","verb","fr-assurer.html","163d27a5fc565af9c07266426fc505da8ceac1a53f887b86a896a6a971d2deb0","https://www.cnrtl.fr/etymologie/assurer",
        ("lat. *assecurare","mettre en sécurité"),"The historically named assecurare is explicitly ad + securus in the independent BAdW volume. The older securus prefix predates the later ad- component."),
}
def run(w,repo,lexique,lexik,pdf,editors):
    import fitz
    if (digest(lexique),digest(lexik),digest(pdf))!=(BOOKPIN,PINS["fr"],ED["03"][1]):raise ValueError("source bytes changed")
    with fitz.open(pdf) as d:
        p=" ".join(d[95].get_text().split())
        if "*assecuro, -avi, -atum, -are. (ad et securus" not in p:raise ValueError("the alternate editor lost the exact earliest ancestor")
    inc,=[a for a in load(w,"integrated-model-scope-evidence","scope_sha256") if a["scope"]==INC]
    if inc["documented_model"]!=PID or inc["word"]!="sécurité" or not inc["frequency_F"]:raise ValueError("not the existing documented incumbent")
    ranks,=[a for a in load(w,"cross-source-model-frontier-ranking","output_sha256") if a["model"]==PID]
    if ranks["global_candidate_inventory_closed"] or ranks["final_representative"] is not None:raise ValueError("not an open experimental model")
    typed={}
    for w0 in S:
        candidates=[a for a in ranks["observed_outside_candidates"] if a["key"]==w0 and {r["POS"] for r in a["observations"]}=={S[w0][1]}]
        if len(candidates)!=1:raise ValueError("outside source word/POS identity changed")
        typed[w0]=candidates[0]
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if r["language"]=="fr"}
    SID=SIDS["fr"];a={}
    for s in (BOOK,SID):
        z=repo/"frequency lists"/s
        if digest(z)!=cfg[s]["sha256"]:raise ValueError("approved weighted sample changed")
        a[s]={word:(code,ipm) for code,g in json.loads(z.read_text(),parse_float=Decimal).items() for word,ipm in g.items() if word in S}
    b={w0:[] for w0 in S}
    with lexique.open(encoding="utf-8-sig",newline="") as d:
        t=csv.DictReader(d,delimiter="\t",quoting=csv.QUOTE_NONE)
        for x in t:
            w0=x["lemme"]
            if w0 in S and x["freqlemlivres"]:
                b[w0].append((t.line_num,x["ortho"],x["cgram"],Decimal(x["freqlemlivres"]),x["islem"]))
    u={w0:[] for w0 in S}
    for line,key,w0,part,ipm in read_fr(lexik,set(S)):u[w0].append((line,key,part,ipm))
    out=[]
    for w0,(bc,pos,fn,pin,url,markers,why) in S.items():
        q=editors/fn
        if digest(q)!=pin or not all(m in " ".join(html.fromstring(q.read_bytes()).text_content().split()) for m in markers):
            raise ValueError("exact original head etymology no longer reconciled")
        v=[x for x in b[w0] if x[2]==bc and x[1]==w0 and x[4]=="1"]
        if len(v)!=1 or len(u[w0])!=1 or u[w0][0][2]!=pos.upper():raise ValueError("printed book or wiki head has competing stems or classes")
        if {x[2] for x in b[w0]}!={bc} or {x[3] for x in b[w0]}!={v[0][3]}:
            raise ValueError("unexpected competing book lexical head")
        if a[BOOK][w0][1]!=v[0][3] or a[SID][w0][1]!=u[w0][0][3]:
            raise ValueError("original lexical strata not equal to exact approved spellings")
        pos_inputs=[]
        for s in cfg:
            n=v[0][3] if s==BOOK else u[w0][0][3] if s==SID else 0
            pos_inputs.append(dict(source=s,ipm=[float(n),float(n) if s in (BOOK,SID) else None]))
        F,W=recalc(pos_inputs,cfg);lo,hi=inc["frequency_F"]
        sources=dict(book=list(v[0][:3]),wiki=list(u[w0][0][:3]),source_pages=[[url,pin],[ROOT+ED["03"][0]+"#page=96",sha256(p.encode()).hexdigest()]])
        out.append(dict(model=PID,scope_word=w0,scope_POS=pos,evidence_locators=sources,why=why,
            incumbent=INC,incumbent_F_range=inc["frequency_F"],candidate_experimental_F=F,weighted_IPM=W,
            crosses_incumbent_proven_lower=F[0]>lo,provably_beats_incumbent_entire_interval=F[0]>hi,
            membership_not_added=True,global_pool_not_approved=True,production_changed=False))
    n="stage643-french-securus-outside-exact-book-wiki-positive-guards"
    r=dict(exact_outside_candidate_floors=len(out),exceeds_incumbent_floor_only=sum(x["crosses_incumbent_proven_lower"] for x in out),
        proven_total_rank_reversals=sum(x["provably_beats_incumbent_entire_interval"] for x in out),
        no_normative_membership_changes=True,no_global_representative_certificate=True,
        production_changed=False,output_sha256=dump(w/(n+".jsonl.gz"),out))
    (w/(n+"-receipt.json")).write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");print(r)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("work","repo","lexique","lexik","pdf","editors"):p.add_argument("--"+a,type=Path,required=True)
    z=p.parse_args();run(z.work,z.repo,z.lexique,z.lexik,z.pdf,z.editors)
