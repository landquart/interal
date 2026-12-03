"""Reconcile exact modern Italian head POS and publisher-unigram frequencies."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import gzip,json,tarfile
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verified_frequency_packet import verify
from review_frequency_model_frontier import recalc
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN,MODERN_PIN,NATIVE_PIN,scan
NOUNS=set("disposizione struttura processo posizione modello".split())
ADJ={"nazionale"}
def rows(w,name,rec,key):
    b=gzip.decompress((w/name).read_bytes())
    if sha256(b).hexdigest()!=json.loads((w/rec).read_text())[key]:raise ValueError("current independent reconstruction changed")
    return list(map(json.loads,b.splitlines()))
def run(w,base,repo,morph,mod,native,expanded=False,shared=False,prefix=False,frontier=False,three_prefix_scope=False,multilingual_numbered=False,contact_history=False,scrib_history=False,natio_inter=False,struct_history=False,documentary_packet=None):
    if (digest(base),digest(morph))!=(BASE_LOCK,ARCHIVE_PIN):raise ValueError("archive or Morph-it changed")
    formation="italian-treccani-classical-and-local-exact-models" if expanded else "it-treccani-priority-early-formations"
    frequency="italian-treccani-expanded-typed-frequencies" if expanded else "it-treccani-priority-typed-frequencies"
    if shared:
        formation="verified-shared-classical-model-paths"
        frequency="italian-shared-classical-original-lexical-frequencies"
    if prefix:
        formation="known-classical-prefix-direct-archived-scopes"
        frequency="italian-strict-prefix-original-typed-frequencies"
    if frontier:
        formation="italian-unresolved-original-frequency-frontier"
        frequency="italian-unresolved-original-frequency-profiles"
    if three_prefix_scope:
        formation="three-publisher-prefix-history-proofs"
        frequency="italian-three-prefix-scope-original-frequencies"
    if multilingual_numbered:
        formation="multilingual-shared-numbered-ancestor-histories"
        frequency="italian-shared-numbered-histories-original-frequencies"
    if contact_history:
        formation="contactus-contagio-shared-first-history"
        frequency="italian-contact-lineage-original-frequencies"
    if scrib_history:
        formation="scrib-explicit-prefix-recipient-histories"
        frequency="italian-scrib-explicit-prefix-original-frequencies"
    if natio_inter:
        formation="natio-and-inter-exact-scope-models"
        frequency="italian-natio-inter-original-frequencies"
    if struct_history:
        formation="structura-independent-historical-branch-scopes"
        frequency="italian-struct-branch-original-frequencies"
    if documentary_packet:
        formation=verify(w,documentary_packet)
        frequency="italian-"+formation+"-original-frequencies"
    rs=[a for a in rows(w,formation+".jsonl.gz",formation+"-receipt.json","output_sha256") if a["language"]=="it"]
    if multilingual_numbered or contact_history or scrib_history or natio_inter or struct_history or documentary_packet:
        rs=[r|{"archive_POS":r["exact_archive_POS"]} for r in rs]
    if three_prefix_scope:
        if len(rs)!=1 or rs[0]["archive_id"]!="et11:membership:8625":raise ValueError("new source is not the verified exact scope")
        rs=[r|{"archive_POS":"noun"} for r in rs]
    wanted={x["word"] for x in rs}
    with tarfile.open(morph,"r:gz") as f:
        a=f.extractfile("current_version/morph-it_048.txt").read()
    if sha256(a).hexdigest()!=MORPH_PIN:raise ValueError("wrong Morph-it version")
    morph_loci=defaultdict(list)
    for n,ln in enumerate(a.decode("latin1").splitlines(),1):
        q=ln.split("\t")
        if len(q)==3 and q[0] in wanted:morph_loci[q[0]].append([n,*q])
    if n!=505074:raise ValueError("full original dictionary table not read")
    with ProcessPoolExecutor(max_workers=2) as p:
        x=p.submit(scan,mod,MODERN_PIN,624122,wanted)
        y=p.submit(scan,native,NATIVE_PIN,805088,wanted)
        en,it=x.result(),y.result()
    wacky=rows(w,"wacky-public-source-spelling-evidence.jsonl.gz","wacky-public-source-receipt.json","raw_reconciliation_sha256")
    originals={r["word"]:r for r in wacky if r["language"]=="it" and r["word"] in wanted}
    sources={q["id"]:q for q in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    out=[];held=[]
    with sql(base) as d:
        for x in rs:
            word=x["word"];pos=x["exact_archive_reading_wordclass"] if prefix else x["archive_POS"] if (expanded or shared or frontier or three_prefix_scope or multilingual_numbered or contact_history or scrib_history or natio_inter or struct_history or documentary_packet) else ("noun" if word in NOUNS else "adj" if word in ADJ else "verb")
            tag={"noun":"NOUN-","adj":"ADJ:","verb":"VER:","adv":"ADV:"}[pos]
            lox=morph_loci[word]
            a,b=en.get(word,[]),it.get(word,[])
            h=originals.get(word,{})
            if not lox or any(ln[2]!=word or not ln[3].startswith(tag) for ln in lox):
                held.append([word,"literal_form_matches_another_lexical_head_or_POS"]);continue
            if len(a)!=1 or len(b)!=1 or (a[0][1],b[0][1])!=(pos,pos):
                held.append([word,"independent_native_or_modern_lexical_head_not_unambiguous"]);continue
            orig=h.get("original_spelling_rows",[])
            if not h.get("corpus_wide_numeric_total_reproduced") or len(orig)!=1 or orig[0][1]!=word:
                held.append([word,"original_unigram_does_not_reconcile_at_exact_spelling"]);continue
            u=h["approved_source_id"]; ipm=float(h["approved_spelling_ipm"])
            data,=d.execute("SELECT payload FROM spelling_frequency WHERE language='it' AND word=? AND mode='exact'",(word,)).fetchone()
            obs=[]
            for q in json.loads(data)["observations"]:
                id=q["source"];lo=0;hi=q["upper_IPM"] if not any(z["match"]!="exact" for z in q["hits"]) else None
                if id==u:
                    prove=[z for z in q["hits"] if z["spelling"]==word and z["match"]=="exact"]
                    if len(prove)!=1 or prove[0]["ipm"]!=ipm:raise ValueError("exact unigram inconsistent with source lock")
                    lo=ipm
                    if hi is not None:hi=ipm
                obs.append(dict(source=id,ipm=[lo,hi]))
            f,v=recalc(obs,sources)
            if f[0]<=0:raise ValueError("positive exact corpus proof required")
            out.append(dict(scope=x["archive_id"],family=x["family"],word=word,language="it",sense=x["sense"],lexeme=x["lexeme"],
               exact_pos=pos,first_component=x["first_component"],model=x["stable_model"],
               dictionary=x["reference"][0],F=f,ipm_by_source=obs,weighted_ipm=v,original_itwac_loci=orig,
               Morph_it_literals=lox,exact_independent_article_positions=[a[0],b[0]],
               no_single_sense_allocation=True,representative=None,production_changed=False))
    report=dict(exact_positive_lexical_lanes=len(out),preserved_nonallocated_word_scopes=held,
     pos_breakdown=dict(Counter(x["exact_pos"] for x in out)),output_sha256=dump(w/(frequency+".jsonl.gz"),out),
     proven_word_POS_not_single_sense_frequency=True,production_changed=False)
    (w/(frequency+"-receipt.json")).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(report,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo","morph","mod","native"):p.add_argument("--"+x,type=Path,required=True)
    p.add_argument("--expanded",action="store_true")
    p.add_argument("--shared",action="store_true")
    p.add_argument("--prefix",action="store_true")
    p.add_argument("--frontier",action="store_true")
    p.add_argument("--three-prefix-scope",action="store_true")
    p.add_argument("--multilingual-numbered",action="store_true")
    p.add_argument("--contact-history",action="store_true")
    p.add_argument("--scrib-history",action="store_true")
    p.add_argument("--natio-inter",action="store_true")
    p.add_argument("--struct-history",action="store_true")
    p.add_argument("--documentary-packet")
    a=p.parse_args();run(a.work,a.base,a.repo,a.morph,a.mod,a.native,a.expanded,a.shared,a.prefix,a.frontier,a.three_prefix_scope,a.multilingual_numbered,a.contact_history,a.scrib_history,a.natio_inter,a.struct_history,a.documentary_packet)
