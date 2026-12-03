"""Record source-original positive/absent spelling evidence for two open French leads."""
from argparse import ArgumentParser
from collections import defaultdict
import csv,json
from pathlib import Path
from hashlib import sha256
from inventory_model_frequency_scopes import digest,dump
from read_public_7z import member_bytes
from expand_complete_sanitas_fr_horizon import fold

HEADWORDS={"sanité","sanitariser","santé","sanitaire"}
COMMON={fold(x) for x in HEADWORDS}|{"sanites"}
WAC="cf58927cf463ba2f8b67a0f2cf21996c0920e1ef9372e8cf592d3ae096aa1b48"
BOOK="637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b"
SUB="dda23c3025fc195b3a7996af26371dcf3abd1aa2cd7218dbbb7c92a49780ab0c"

def run(work):
    a=work/"wacky/fr.7z";b=work/"Lexique383-original.tsv";c=work/"opensubtitles/2018-fr.txt"
    if (digest(a),digest(b),digest(c))!=(WAC,BOOK,SUB):raise ValueError("raw corpus source changed")
    wac=defaultdict(list);book=defaultdict(list);subs=defaultdict(list)
    raw=b"";i=0
    for chunk in member_bytes(a):
        p=(raw+chunk).split(b"\n");raw=p.pop()
        for line in p:
            i+=1
            count,sep,w=line.partition(b"\t");s=w.rstrip(b"\r").decode("latin1")
            h=fold(s)
            if h in COMMON:wac[h].append([i,s,int(count)])
    if i!=5182078:raise ValueError("actual official frWaC list did not complete")
    with b.open(encoding="utf8",newline="") as fh:
        for i,r in enumerate(csv.DictReader(fh,delimiter="\t",quoting=csv.QUOTE_NONE),2):
            name=r["lemme"];h=fold(name)
            if h in COMMON and r["islem"]=="1" and r["lemme"]==r["ortho"]:
                book[h].append([i,name,r["cgram"],r["freqlemlivres"]])
    with c.open(encoding="utf8") as fh:
        for i,line in enumerate(fh,1):
            s,_,n=line.rstrip().rpartition(" ");h=fold(s)
            if h in COMMON:subs[h].append([i,s,int(n)])
    o=[]
    for x in sorted(HEADWORDS):
        k=fold(x)
        rr=dict(word=x,raw_wac_lemma_spelling_rows=wac[k],raw_book_lemma_pos_rows=book[k],
            raw_subtitle_surface_spelling_rows=subs[k],possible_plural_wac_rows=wac["sanites"] if x=="sanité" else [],
            raw_wordform_absence_not_assigned_lexical_zero=True,scope_positive_F_not_certified_by_this_audit=True)
        o.append(rr)
    r=dict(original_exact_title_count=len(o),waC="complete originals spelling rows, not lexeme-specific meanings",
           exact_sources_sha256=[WAC,BOOK,SUB],output_sha256=dump(work/"sanitas-original-corpus-title-occurrences.jsonl.gz",o),
           changed_F_or_frequency_count=False,production_changed=False)
    (work/"sanitas-original-corpus-title-occurrences-receipt.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n")
    print({**r,"observed":{x["word"]:[sum(y[2] for y in x["raw_wac_lemma_spelling_rows"]),
        len(x["raw_book_lemma_pos_rows"]),sum(y[2] for y in x["raw_subtitle_surface_spelling_rows"])] for x in o}},flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__);p.add_argument("--work",type=Path,required=True);run(p.parse_args().work)
