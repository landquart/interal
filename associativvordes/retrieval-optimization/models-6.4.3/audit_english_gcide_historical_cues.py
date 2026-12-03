"""Census exact Webster/GCIDE historical entry loci for accepted English archive scopes."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from html import unescape
from pathlib import Path
import gzip,json,re,tarfile,unicodedata as U
from inventory_model_frequency_scopes import dump,digest
from reopen_classical_model_chains import read_classical,latin

ARCH="22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42"
URL="https://gcide.gnu.org.ua/"
ENT=re.compile(rb"<ent>(.*?)</ent>",re.S|re.I)
ETY=re.compile(rb"<ety>(.*?)</ety>",re.S|re.I)
POS=re.compile(rb"<pos>(.*?)</pos>",re.S|re.I)
TERMS=re.compile(rb"<ets>(.*?)</ets>",re.S|re.I)
ALT=re.compile(rb"\b(?:perhaps|probably|uncertain|doubtful|cf\.|compare)\b",re.I)
def text(body):
    return " ".join(unescape(re.sub(rb"<[^>]*>"," ".encode(),body).decode("iso-8859-1")).split())
def norm(x):return U.normalize("NFC",x.strip()).casefold()
def run(w,source,lewis):
    if digest(source)!=ARCH:raise ValueError("GCIDE release changed")
    cp=read_classical(lewis)
    d=json.loads((w/"integrated-model-scope-evidence-receipt.json").read_text())
    raw=gzip.decompress((w/"integrated-model-scope-evidence.jsonl.gz").read_bytes())
    if sha256(raw).hexdigest()!=d["scope_sha256"]:raise ValueError("exact archive ledger changed")
    previous=w/"gcide-checkpoint41-already-documented-scopes.json"
    if digest(previous)!="dc34bc22056dba1713c802f0d4971af05610c0360704a846233d1d5c0baa3551":raise ValueError("fixed earlier classification changed")
    prior=set(json.loads(previous.read_text()))
    scopes=defaultdict(list);metrics=Counter()
    for q in map(json.loads,raw.splitlines()):
        if q["language"]!="en" or q["authority"]!="exact_confirmed_archive_scope" or q["role"] not in {"member","representative"}:continue
        metrics["active_confirmed_archive_English_derivatives"]+=1
        if q["scope"] in prior:
            if not q["documented_model"]:raise ValueError("earlier documented chain missing")
            metrics["already_confirmed_model"]+=1;continue
        scopes[norm(q["word"])].append([q["scope"],q["family"]])
    seen=defaultdict(list); archives=[]
    with tarfile.open(source,"r|xz") as a:
        for item in a:
            if not re.fullmatch(r"gcide-0\.54/CIDE\.[A-Z]",item.name):continue
            s=a.extractfile(item).read()
            archives.append([item.name,sha256(s).hexdigest()])
            rows=list(ENT.finditer(s));metrics["all_historical_entry_blocks"]+=len(rows)
            for n,m in enumerate(rows):
                word=norm(text(m[1]))
                if word not in scopes:continue
                end=rows[n+1].start() if n+1<len(rows) else len(s)
                block=s[m.start():end]
                e=ETY.search(block);p=POS.search(block)
                terms=[]
                if e:
                    for i,t in enumerate(TERMS.finditer(e[1])):
                        spelling=text(t[1]); head=latin(spelling)
                        c=cp.get(head,[])
                        if len(c)==1 and c[0]["stated_parent_keys"]:
                            terms.append(dict(ety_token_slot=i,term=spelling,strict_classical_parents=c[0]["stated_parent_keys"],
                                   classical_locus=[c[0]["entry"],c[0]["byte_sha256"]]))
                seen[word].append(dict(member=item.name,byte_offset=m.start(),archive_entry_sha256=sha256(block).hexdigest(),
                    printed_POS=text(p[1]) if p else None,notes_have_comparatives_or_uncertainty=bool(e and ALT.search(e[1])),
                    contains_etymology=bool(e),formative_cue_terms=terms))
    out=[]
    for word,k in sorted(scopes.items()):
        e=seen[word]
        if not e:metrics["no_exact_historical_head_route"]+=len(k);continue
        metrics["exact_historical_head_candidate_scopes"]+=len(k)
        metrics["with_corroborable_classical_parent"]+=int(any(q["formative_cue_terms"] for q in e))
        metrics["duplicate_exact_head_reading_must_be_reviewed"]+=int(len(e)>1)
        out.append(dict(word=word,exact_archive_scopes=k,historical_entries=e,
                    lemma_review_still_required=True,frequency_not_inferred=True,new_model_key_assigned=False))
    if metrics["already_confirmed_model"]!=len(prior):raise ValueError("earlier exact archive changed")
    if len(archives)!=26:raise ValueError("incomplete documented English alphabet partition")
    report=dict(provider=URL,source_archive_sha256=ARCH,source_alphabet_file_sha256=archives,metrics=dict(metrics),
       official_entry_text_reproduced_in_export=False,documentary_links_without_noun_autoassignment=True,
       output_sha256=dump(w/"english-gcide-exact-historical-cues.jsonl.gz",out),production_changed=False)
    (w/"english-gcide-exact-historical-cues-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in report.items() if k!="source_alphabet_file_sha256"},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","source","lewis"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.source,a.lewis)
