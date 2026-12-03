"""Find strictly scoped original Italian context counts for remaining literal adjective and infinitive lexemes."""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor,as_completed
from pathlib import Path
from zipfile import ZipFile
import json
import replay_italian_2018_subtitle_lexical_contexts as old
import reconstruct_open_subtitles_2016_spanish_title_sample as upstream

# Only candidate-specific low-risk adjective / infinitive contexts; a
# separate morphological corpus proof still rejects competing head readings.
ADJ="molto assai poco piuttosto abbastanza estremamente troppo veramente"
VERB="può possono possiamo dovrebbe devono deve doveva vuole voleva vorrei dobbiamo posso"
ADV="parlare parlare festeggiare rappresentare rispondere lavorare scrivere"
SIZES={
 "conforme":("4463",ADJ,"conformi",ADJ),
 "curioso":("3384",ADJ,"curiosa",ADJ),
 "misurabile":("7015",ADJ,"misurabili",ADJ),
 "oculare":("169",ADJ,"oculari",ADJ),
 "perfetto":("1355",ADJ,"perfette",ADJ),
 "pugnace":("9583",ADJ,"pugnaci",ADJ),
 "restringere":("11261",VERB,None,None),
 "restrittivo":("11264",ADJ,"restrittive",ADJ),
 "sicuro":("3383",ADJ,"sicure",ADJ),
 "degnamente":("3804",ADV,None,None),
}
def run(w,index,wordforms):
    reference=json.loads((w/"opus2018-it-exact-case-context-receipt.json").read_text())
    if not reference["matched_all_candidate_controls"] or reference["full_crc_verified_unique_films"]!=55829 or reference["pinned_original_identity"]!=old.ETAG:
        raise ValueError("earlier full release controls did not verify")
    if index.stat().st_size!=old.SIZE:raise ValueError("foreign Italian release index")
    with ZipFile(index) as z:
        first={};records=z.infolist()
        if len(records)!=190680:raise ValueError("source member count changed")
        for q in records:
            if q.filename.startswith("OpenSubtitles/xml/it/") and q.filename.endswith(".xml"):
                first.setdefault(q.filename.rsplit("/",1)[0].lower(),q)
    if len(first)!=55829:raise ValueError("independent title rule differs")
    batch=[]
    for q in sorted(first.values(),key=lambda t:t.header_offset):
        a=q.header_offset;b=min(old.CENTRAL,a+q.compress_size+1200)
        if batch and a-batch[-1][1]<4*1024*1024 and b-batch[-1][0]<=64*1024*1024:
            aa,bb,refs=batch[-1];batch[-1]=(aa,max(b,bb),refs+[q])
        else:batch.append((a,b,[q]))
    context={}
    for sg,(i,gr,pl,grp) in SIZES.items():
        context[sg.encode()]={s.encode() for s in gr.split()}
        if pl:context[pl.encode()]={s.encode() for s in grp.split()}
    old.CONTEXTS=context
    old.WB|=context.keys()
    upstream.URL=old.URL
    stored=w/"opus2018-it-open-predicate-frontier-checkpoint.json"
    got={x["batch"]:x for x in json.loads(stored.read_text())} if stored.exists() else {}
    if any(not 0<=i<len(batch) or v["documents"]!=len(batch[i][2]) for i,v in got.items()):raise ValueError("checkpoint range changed")
    approved={q[0]:int(q[1]) for ln in wordforms.open() if (q:=ln.strip().rsplit(" ",1)) and q[0].encode() in old.WB}
    def receipt():
        ab=Counter();bc=Counter()
        for v in got.values():ab.update(v["normalized"]);bc.update(v["adjacent_pos_contexts"])
        if any(k in approved and n>approved[k] for k,n in ab.items()):raise ValueError("subset exceeds original wordform release")
        report=dict(verified_unique_films_so_far=sum(v["documents"] for v in got.values()),total_original_unique_films=55829,
            crc_checked_source_range_batches=len(got),total_original_range_batches=len(batch),
            dedicated_typed_context_target_forms={k.decode():int(bc.get(k.decode(),0)) for k in sorted(context)},
            full_range_done=len(got)==len(batch),observed_token_accounting={k:[int(ab.get(k,0)),v] for k,v in approved.items()},
            original_first_title_rule_unchanged=True,exact_source_etag=old.ETAG,observed_zeroes_do_not_fix_lexical_frequency=True,
            assigned_lexeme_frequency=False,production_changed=False)
        (w/"opus2018-it-open-predicate-frontier-contexts-receipt.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    with ThreadPoolExecutor(max_workers=4) as e:
        futures={e.submit(old.fetch,*x):i for i,x in enumerate(batch) if i not in got}
        for f in as_completed(futures):
            i=futures[f];got[i]=f.result()|{"batch":i}
            if len(got)%5==0 or len(got)==len(batch):
                p=stored.with_suffix(".partial");p.write_text(json.dumps([got[k] for k in sorted(got)],ensure_ascii=False)+"\n");p.replace(stored)
                receipt();print("verified Italian original subtitle ranges",len(got),len(batch),flush=True)
    receipt()
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","index","wordforms"):p.add_argument("--"+n,type=Path,required=True)
    a=p.parse_args();run(a.work,a.index,a.wordforms)
