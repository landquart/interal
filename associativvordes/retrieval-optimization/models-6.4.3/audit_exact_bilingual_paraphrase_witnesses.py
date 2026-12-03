"""Screen exact English dictionary translation groups for bilingual archive alignment."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import gzip,json,re,unicodedata
from inventory_model_frequency_scopes import digest,dump
from verify_english_gcide_first_models import load

CYR=re.compile(r"^[а-яё]+(?:[- ][а-яё]+){0,3}$",re.I)
ENG=re.compile(r"^[a-z]+(?:[- ][a-z]+){0,3}$",re.I)
EN_PIN="4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99"
def normalize(s):
    return " ".join(unicodedata.normalize("NFC",s).casefold().strip().split())
def loans(r):
    # Treat present-day section qualifiers as part of the sense; no broad
    # prefix/suffix manipulation and no stripping technical labels.
    for gl in r["candidate_current_glosses"]:
        ns=normalize(gl).strip(".")
        if r["candidate_current_dictionary_POS"]=="verb" and ns.startswith("to "):ns=ns[3:]
        if ENG.fullmatch(ns):yield ns
def run(w,dictionary):
    expected={"sha256":EN_PIN,"rows":1499161}
    if digest(dictionary)!=expected["sha256"]:raise ValueError("English pinned edition identity changed")
    rows=load(w,"stage643-one-slot-legacy-gloss-recovery-queue","local_private_candidate_queue_sha256")
    target=defaultdict(list); states=Counter()
    for q in rows:
        ru=normalize(q["archival_gloss"]).strip(".")
        if q["language"] in {"en","ru"} or not CYR.fullmatch(ru):continue
        for english in set(loans(q)):
            target[english,q["candidate_current_dictionary_POS"]].append([q,ru])
    # CSV transliteration or bilingual convenience isn't an exact lexical
    # correspondence. The official English article must place both words in
    # the same explicitly labeled sense translation group.
    heads=sorted({x[0] for x in target})
    pat=(re.compile(rb'"word"\s*:\s*"(?:'+b'|'.join(re.escape(k.encode()) for k in heads)+rb')"',re.I) if heads else None)
    out=[]
    with gzip.open(dictionary,"rb") as stream:
        for n,line in enumerate(stream,1):
            if pat is None or not pat.search(line):continue
            r=json.loads(line)
            if r.get("lang_code")!="en":continue
            w0=r.get("word","");group=target.get((normalize(w0),r.get("pos")))
            if not group:continue
            states["exact_english_head_POS_candidate_articles"]+=1
            tr=defaultdict(lambda:defaultdict(set))
            for p in r.get("translations",()):
                if not p.get("sense") or not p.get("word") or not p.get("code"):continue
                tr[normalize(p["sense"])][p["code"]].add(normalize(p["word"]))
            for row,ru in group:
                for sense,b in tr.items():
                    if ru in b["ru"] and normalize(row["word"]) in b[row["language"]]:
                        out.append(dict(archive_id=row["scope"],word=row["word"],language=row["language"],lexeme=row["lexeme"],sense=row["sense"],
                            reconstructed_sense_group=sense,english_dictionary_head=w0,english_dictionary_locus=[expected["sha256"],n,sha256(line).hexdigest()],
                            candidate_native_locus=row["candidate_current_locus"],documented_Russian_translation_as_archive_label=ru,
                            not_an_independent_etymological_source=True,lexeme_or_first_formative_model_not_assigned=True,production_changed=False))
    if n!=expected["rows"]:raise ValueError("English edition was not fully checked")
    # Report ambiguity rather than resolving multiple gloss groups from a
    # single matching spelling. No same-POS homograph is guessed away.
    grouped=defaultdict(set)
    for x in out:grouped[x["archive_id"]].add((x["english_dictionary_head"],x["reconstructed_sense_group"]))
    name="stage643-exact-bilingual-archive-gloss-witnesses"
    rec=dict(short_Russian_labels_in_exact_legacy_candidate_slots=len({q[0]["scope"] for ll in target.values() for q in ll}),
        locked_English_columns=n,english_articles_checked_for_target_groups=states["exact_english_head_POS_candidate_articles"],
        exact_crosslinguistic_translation_group_witnesses=len(out),distinct_scopes_with_at_least_one_witness=len(grouped),
        distinct_scopes_with_multiple_translated_sense_groups=sum(len(v)>1 for v in grouped.values()),
        translation_witness_is_not_model_approval=True,production_changed=False,private_witness_queue_sha256=dump(w/(name+".jsonl.gz"),out))
    (w/(name+"-receipt.json")).write_text(json.dumps(rec,sort_keys=True,indent=2)+"\n");print(rec)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","dictionary"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.dictionary)
