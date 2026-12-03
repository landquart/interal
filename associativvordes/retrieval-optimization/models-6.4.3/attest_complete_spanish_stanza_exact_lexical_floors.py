"""Get conservative lowercase lexical floors from exact whole-source Stanza replay."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal
import gzip,json,tarfile
from hashlib import sha256
from pathlib import Path
from urllib.parse import quote
from audit_stanza_spanish_wordform_mass import RAW,MIN,SOURCE,DEN,ipm,read
from inventory_model_frequency_scopes import digest,dump

SCOPE={
 "695":("audición","NOUN"),"704":("auditoría","NOUN"),
 "12386":("valor","NOUN"),"12396":("evaluación","NOUN"),
 "12395":("evaluar","VERB"),"12391":("valorizar","VERB"),
 "10233":("sanidad","NOUN"),"12715":("vocalista","NOUN"),
 "12714":("vocalizar","VERB"),"9576":("pugnaz","ADJ"),"12387":("valioso","ADJ"),
}
# Same-spelling current homographs remain held even if Stanza assigns a noun tag.
BLOCK=("auditorio","vocal","auditor","nutriente","sanitario")
def run(w,raw,filtered):
    if (digest(raw),digest(filtered))!=(RAW,MIN):raise ValueError("approved Spanish originals changed")
    rec=json.loads((w/"stanza-es-contributors-full-june2026-all-receipt.json").read_text())
    if not rec["byte_identical_to_locked_approved_file"]:raise ValueError("must exactly reproduce original Stanza branch")
    p=w/"stanza-es-contributors-full-june2026-all-all-wordforms.jsonl.gz"
    buf=gzip.decompress(p.read_bytes())
    if sha256(buf).hexdigest()!=rec["all_wordform_contributor_sha256"]:raise ValueError("changed exact contributor ledger")
    tgt={a for a,_ in SCOPE.values()}|set(BLOCK)
    arr=defaultdict(list)
    for n,b in enumerate(buf.splitlines(),1):
        z=json.loads(b)
        if z["lemma"] in tgt:arr[z["lemma"]].append(z)
    if n!=101981:raise ValueError("incomplete historical converter provenance")
    with tarfile.open(raw,"r:gz") as z:
        f=z.extractfile("es_wordlist.json")
        if f is None:raise ValueError("original wordform table missing")
        st=json.load(f)
    by=Counter()
    for a,b in st.items():
        if (a:=a.casefold()) in tgt:by[a]+=b
    tb=read(filtered)
    base=read(w.parent/"interal641/repo/associativvordes/frequency lists"/SOURCE)
    out=[];held={}
    for id,(word,pos) in sorted(SCOPE.items()):
        if word not in st or word not in base or word not in tb:
            held[word]="literal_wordform_not_in_all_pinned_layers";continue
        rows=[x for x in arr[word] if x["word"]==word]
        if len(rows)!=1 or rows[0]["isolated_predicted_POS"]!=pos:
            held[word]="isolated_current_form_does_not_reproduce_required_lexical_category";continue
        sourcecount=int(round(Decimal(tb[word][1])*DEN/1_000_000))
        rawlow=st[word];rm=by[word]-sourcecount
        if not 0<=rm<rawlow:
            held[word]="source_mass_not_lowercase_reconciled";continue
        # A supported lowercase source row is part of the wordform aggregate.
        # Other input forms remain upper mass and may be ambiguous. The dictionary,
        # not the single-word model label, is the lexical identity authority.
        low=float(ipm(rawlow-rm));high=float(base[word][1])
        if not 0<low<=high:raise ValueError("incompatible lower source bound")
        out.append(dict(archive_id=id,word=word,source=SOURCE,
                  dictionary="https://dle.rae.es/"+quote(word),
                  proof_status="positive_exact_lowercase_lexical_lower_proven",
                  original_raw_lowercase_count=rawlow,original_folded_count=by[word],
                  original_cleaned_folded_count=sourcecount,cleaning_uncertain_case_count=rm,
                  confirmed_lowercase_singular_loci=rows,
                  contributing_wordform_rows=len(arr[word]),actual_lexical_source_IPM=[low,high],
                  entire_lemma_allocated_to_single_sense=False,ranking_override=False))
    r=dict(candidate_exact_review_scopes=len(SCOPE),scopes=len(out),held_scopes=held,
           separately_held_ambiguities=sorted(BLOCK),complete_original_stanza_sha256=rec["recomputed_approved_file_sha256"],
           no_initial_words_changed=True,production_changed=False,
           output_sha256=dump(w/"stanza-es-byte-exact-lexical-floors.jsonl.gz",out))
    (w/"stanza-es-byte-exact-lexical-floors-receipt.json").write_text(json.dumps(r,ensure_ascii=False,indent=2,sort_keys=True)+"\n")
    print(r,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","raw","filtered"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work.resolve(),a.raw,a.filtered)
