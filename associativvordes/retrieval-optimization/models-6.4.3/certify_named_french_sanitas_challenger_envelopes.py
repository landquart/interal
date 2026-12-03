"""Bound two already documented outside French challenger scopes in exact original releases."""
from argparse import ArgumentParser
from collections import defaultdict
import gzip,json,re
from hashlib import sha256
from pathlib import Path
from inventory_model_frequency_scopes import digest,dump
from read_public_7z import member_bytes
from recover_public_wac_unigrams import SOURCES
from review_frequency_model_frontier import recalc

MODEL="stage643:model:san:fr:latin-pivot:sanitas"
SUB="fr/hermit_2018_fr_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json"
WAC="fr/sorted.fr.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
LEX="fr/lexik.wikipedia.lemma.cleaned_ipm6.json"
BOOK="fr/lexique383.livres.lemma.cleaned_ipm6.json"
P=re.compile(rb"^sanitaris",re.I)
N={b'sanit\xe9',b'sanit\xe9s',b'sanite',b'sanites'}
def run(work,repo):
    lo=json.loads((work/"sanitas-fr-outer-horizon-receipt.json").read_text())["verified_sante_F_lower"]
    r=json.loads((work/"hermit-lookup-final-filter-provenance-receipt.json").read_text())
    a=gzip.decompress((work/"hermit-lookup-final-filter-provenance.jsonl.gz").read_bytes())
    if sha256(a).hexdigest()!=r["output_sha256"]:raise ValueError("changed source probe")
    fr,=[z for x in a.splitlines() if (z:=json.loads(x))["source"]==SUB]
    if not fr["byte_identical_uncleaned"]:raise ValueError("incomplete exact subtitle proof")
    path=work/"opensubtitles/2018-fr.txt"
    s=json.loads((work/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]["2018-fr"]
    if digest(path)!=s["original_sha256"]:raise ValueError("wrong original subtitles")
    found=[];nouns=[];cts=0
    for n,b in enumerate(path.open("rb"),1):
        t,c=b.strip().rsplit(maxsplit=1)
        cts+=int(c)
        if P.match(t):found.append([n,t.decode("utf8"),int(c)])
        if t.decode("utf8").casefold().encode("latin1",errors="ignore") in N:
            nouns.append([n,t.decode("utf8"),int(c)])
    if n!=s["raw_line_count"] or cts!=s["raw_corpus_count"]:raise ValueError("subtitle census differs")
    if found or any(fr["heads"]["sanitariser"][a] for a in ("historical_intermediate","approved_cleaned","original_contributors")):
        raise ValueError("French verb subtitle scope has to be measured, not assumed empty")
    nom=fr["heads"]["sanité"]
    if nom["approved_cleaned"][-1]!=nom["historical_intermediate"][-1] or len(nom["original_contributors"])!=1:
        raise ValueError("different precise noun subtitle count")
    _,archive,pin,den,_,rows,total=SOURCES["fr"]
    path=work/"wacky/fr.7z"
    if digest(path)!=archive:raise ValueError("wrong original frWaC body")
    t=0;j=0;left=b"";h=sha256(); slots=defaultdict(list)
    for b in member_bytes(path):
        h.update(b)
        lines=(left+b).split(b"\n");left=lines.pop()
        for q in lines:
            k,v=q.rstrip(b"\r").split(b"\t",1)
            j+=1;k=int(k);t+=k
            if v.lower() in N:slots["sanité"].append([j,v.decode("latin1"),k])
            if P.match(v):slots["sanitariser"].append([j,v.decode("latin1"),k])
    if (j,t,h.hexdigest())!=(rows,total,pin):raise ValueError("complete native wordform scope changed")
    cfg={r["id"]:r for r in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"] if r["language"]=="fr"}
    configured=repo/"frequency lists"/LEX
    if digest(configured)!=cfg[LEX]["sha256"]:raise ValueError("approved named lexeme list changed")
    lexik={word:value for e in json.loads(configured.read_text()).values()
           for word,value in e.items() if word.casefold().encode("latin1",errors="ignore") in N or word.startswith("sanitaris")}
    found=[]
    for w in ("sanité","sanitariser"):
        weak_book=None
        only_web=slots[w];u=sum(x[2] for x in only_web)*1_000_000/den
        wiki=sum(v for k,v in lexik.items() if
                 (k.casefold().encode("latin1",errors="ignore") in N if w=="sanité" else k.startswith("sanitaris")))
        sub=max(nom["approved_cleaned"][-1],sum(x[-1] for x in nouns)*1_000_000/fr["original_actual_denominator"]) if w=="sanité" else 0
        ipms=[{"source":s,"ipm":[0,v]} for s,v in ((SUB,sub),(WAC,u),(LEX,wiki),(BOOK,weak_book))]
        F,_=recalc(ipms,cfg)
        if F[1]>=lo:raise ValueError("external contender still competitive")
        found.append(dict(word=w,model=MODEL,language="fr",F=F,incumbent_floor=lo,bounded_sources=ipms,
             original_native_lemma_upper_envelope=only_web,subtitle_noun_envelope=nouns if w=="sanité" else [],
             kept_unverified_book_frequency_null=True,
             participates_in_authorized_normative_index=False,complete_model_inventory=False,final_representative=None))
    r=dict(original_native_web_rows=j,original_subtitle_rows=n,strictly_below_archive_incumbent=len(found),
        other_original_wordforms_needing_independent_history=["sanitarisation","sanitariste","sanitaristes"],
        from_same_model_not_assumed_for_new_wordforms=True,globally_complete_models=0,production_changed=False,
        output_sha256=dump(work/"verified-french-sanitas-outside-bounds.jsonl.gz",found))
    (work/"verified-french-sanitas-outside-bounds-receipt.json").write_text(json.dumps(r,indent=2,ensure_ascii=False,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);p.add_argument("--repo",type=Path,required=True)
    a=p.parse_args();run(a.work,a.repo)
