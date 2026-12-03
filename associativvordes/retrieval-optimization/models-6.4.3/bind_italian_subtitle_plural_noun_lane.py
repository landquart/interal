"""Use exact approved Italian lookup preimages only where the noun form is unique."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
import gzip,json,tarfile
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN
from review_frequency_model_frontier import recalc
import reconstruct_hermit_lookup_pipeline as replay
TARGETS={"struttura","strutture","processo","processi","modello","modelli","nazionale","nazionali"}
NOUN={"struttura":"11335"}
HOLD={"processo","modello","nazionale"}
def run(w,base,repo,morph,package,wheel,src):
    if (digest(base),digest(morph))!=(BASE_LOCK,ARCHIVE_PIN):raise ValueError("archive or exact lexical dictionary drift")
    with tarfile.open(morph,"r:gz") as z:
        raw=z.extractfile("current_version/morph-it_048.txt").read()
    if sha256(raw).hexdigest()!=MORPH_PIN:raise ValueError("incorrect Morph-it lemma evidence")
    md={}
    for n,s in enumerate(raw.decode("latin1").splitlines(),1):
        q=s.split("\t")
        if len(q)==3 and q[0] in TARGETS:md.setdefault(q[0],[]).append([n,q[1],q[2]])
    if n!=505074:raise ValueError("whole Morph-it dictionary was not read")
    r=json.loads((w/"it-treccani-priority-early-formations-receipt.json").read_text())
    b=gzip.decompress((w/"it-treccani-priority-early-formations.jsonl.gz").read_bytes())
    if sha256(b).hexdigest()!=r["output_sha256"]:raise ValueError("publisher exact lexical binding changed")
    exact={x["word"]:x for x in map(json.loads,b.splitlines()) if x["word"] in NOUN}
    pin=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]
    replay.TRACK["it"].update(TARGETS)
    c=[]
    with ProcessPoolExecutor(max_workers=2) as p:
        futures=[p.submit(replay.go,"it",y,package,wheel,src,repo,pin[y+"-it"]) for y in ("2016","2018")]
        for f in futures:c.append(f.result())
    sources={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    attested= {}; held={}
    for record in c:
        if not record["byte_identical_uncleaned"]:raise ValueError("full published native lookup counts differ")
        for q in sorted(set(NOUN)|HOLD):
            a=record["heads"][q]
            if a["historical_intermediate"][-1]!=a["approved_cleaned"][-1] or a["replayed_ipm"]!=a["approved_cleaned"][-1]:
                raise ValueError("final approved source count differs from original replay")
            contributors={row[1]:md.get(row[1],[]) for row in a["original_contributors"]}
            all_noun=bool(contributors and all(rows and all(m[1]==q and m[2].startswith("NOUN-") for m in rows) for rows in contributors.values()))
            if q in NOUN:
                if not all_noun:raise ValueError("no independently unambiguous noun preimage")
                attested[record["source"]]=dict(word=q,contributor_lexical_rows=contributors,
                  raw_original_loci=a["original_contributors"],IPM=a["approved_cleaned"][-1],
                  original_denominator=record["original_actual_denominator"])
            else:
                if all_noun:raise ValueError("formerly ambiguous control needs fresh review")
                held.setdefault(q,{})[record["source"]]=contributors
    q,=exact.values()
    with sql(base) as db:
        a,=db.execute("SELECT payload FROM spelling_frequency WHERE language='it' AND word=? AND mode='exact'",(q["word"],)).fetchone()
    ob=[]
    for z in json.loads(a)["observations"]:
        src=z["source"]; lo=0; hi=z["upper_IPM"] if not any(t["match"]!="exact" for t in z["hits"]) else None
        if src in attested:
            lo=attested[src]["IPM"]
            if not any(h["spelling"]==q["word"] and h["ipm"]==lo and h["match"]=="exact" for h in z["hits"]):
                raise ValueError("verified subtitle amount isn't in frozen spelling evidence")
            if hi is not None:hi=lo
        ob.append(dict(source=src,ipm=[lo,hi]))
    f,ipm=recalc(ob,sources)
    if not 0<f[0]<=f[1]:raise ValueError("cannot apply unverified nonpositive lexical lower")
    out=dict(scope=q["archive_id"],word=q["word"],family=q["family"],language="it",lexeme=q["lexeme"],sense=q["sense"],
      first_component=q["first_component"],model=q["stable_model"],dictionary=q["reference"][0],F=f,weighted_ipm=ipm,
      ipm_by_source=ob,typed_subtitle_lexical_loci=attested,individual_sense_frequency_assigned=False,
      final_representative=None,production_changed=False)
    p=dict(original_replay_editions=len(c),subtitles_selected_point_lanes=len(attested),
       unresolved_homographs=held,confirmed_lexical_scopes=1,production_changed=False,
       output_sha256=dump(w/"italian-subtitle-exact-plural-noun-frequency.jsonl.gz",[out]))
    (w/"italian-subtitle-exact-plural-noun-frequency-receipt.json").write_text(json.dumps(p,indent=2,sort_keys=True)+"\n")
    print(out,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","repo","morph","package","wheel","src"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.repo,a.morph,a.package,a.wheel,a.src)
