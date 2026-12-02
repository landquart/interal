"""Give exact, reviewed French lexemes a corpus lower bound, never a sense IPM."""
from argparse import ArgumentParser
from collections import defaultdict,Counter
from decimal import Decimal,ROUND_HALF_UP
import gzip
from hashlib import sha256
import json
from pathlib import Path
from inventory_model_frequency_scopes import digest,sql,dump
from recover_corpus_pos_strata import read_fr,PINS
from replay_raw_ipm_sources import same
from review_frequency_model_frontier import recalc,WEB

# review of dictionary article + source POS: not a global capitalization rule.
CERT={
 "incertain":("ADJ","https://www.cnrtl.fr/definition/incertain","The adjective is independent of nominalized uses and has one modern adjectival lexical identity."),
 "pressentir":("VERB","https://www.cnrtl.fr/definition/pressentir","The dictionary documents one verb of anticipating or probing. Its specific corpus row is verbal and is not assigned to one sense."),
 "soliste":("NOUN","https://www.cnrtl.fr/definition/soliste","The soloist noun and its extensions are one lexical noun. The source is a noun lemma rather than a different spelling or form."),
 "valable":("ADJ","https://www.cnrtl.fr/definition/valable","The source has one adjective for validity/applicability with no second independent etymology at the same POS."),
}
HOLD={
"recourir":"The stage review covers running again only. The exact French corpus aggregate also contains the highly frequent appeal/resort readings; no allocation to this individual reading.",
"serveur":"The waiter's exact reading and the computer server article need a separately supported lemma identity. Same POS and spelling do not certify the current sense.",
}

def run(work,base,overlay,repo,fr):
    if digest(fr)!=PINS["fr"]:raise ValueError("wrong corpus file")
    data=gzip.decompress((work/"reviewed-first-model-formations-13.jsonl.gz").read_bytes())
    pin=json.loads((work/"reviewed-first-model-formations-receipt.json").read_text())
    if sha256(data).hexdigest()!=pin["output_sha256"]:raise ValueError("review notes changed")
    corp=defaultdict(list)
    for line,rid,w,pos,ipm in read_fr(fr,set(CERT)|set(HOLD)):
        if ipm>0:corp[w,pos].append((line,rid,ipm))
    locked={s["id"]:s for s in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    out=[];states=Counter()
    with sql(base) as d,sql(overlay) as o:
        for a in map(json.loads,data.splitlines()):
            w=a["word"];i=a["archive_id"].split(":")[-1]
            if a["language"]!="fr" or w not in CERT and w not in HOLD:continue
            proof=o.execute("""SELECT a.word,a.archive_status,c.family,c.lexeme,c.sense
                         FROM archive_evidence a JOIN development_archive_crosswalk c ON a.id=c.archive_id
                         WHERE a.id=? AND c.linkage IN ('exact_archival_scope','exact_archival_scope_with_editorial_note')""",(i,)).fetchall()
            if proof!=[(w,"confirmed",a["family"],a["lexeme"],a["sense"])]:
                states["exact_prior_membership_scope_not_bound"]+=1;continue
            if w in HOLD:
                states["insufficient_identity_no_frequency_transfer"]+=1
                out.append({"scope":a["archive_id"],"word":w,"first_component":a["first_documented_component"],
                     "result":"insufficient_identity_no_frequency_transfer","reason":HOLD[w],"F":None})
                continue
            pos,url,reason=CERT[w]
            E=corp[w,pos]
            if len(E)!=1:
                states["no_unique_positive_corpus_pos_row"]+=1;continue
            line,row,ipm=E[0]
            obs0=d.execute("SELECT payload FROM spelling_frequency WHERE language='fr' AND word=? AND mode='exact'",(w,)).fetchone()
            if not obs0:states["no_locked_aggregate_profile"]+=1;continue
            old=json.loads(obs0[0]);observations=[]
            for ob in old["observations"]:
                key=ob["source"];upper=ob["upper_IPM"];lo=0
                if any(r["match"]!="exact" for r in ob["hits"]):upper=None
                if key==WEB:
                    exact=[x for x in ob["hits"] if x["match"]=="exact" and x["spelling"]==w]
                    total=sum((x[2] for (title,p),rows in corp.items() if title==w for x in rows),Decimal(0))
                    if len(exact)!=1 or not same(float(total.quantize(Decimal(".000001"),rounding=ROUND_HALF_UP)),exact[0]["ipm"]) or float(ipm)>exact[0]["ipm"]+1e-10:
                        states["raw_pos_total_not_reconciled_to_approved_spelling"]+=1;break
                    lo=float(ipm)
                    if not any(r["match"]!="exact" for r in ob["hits"]):upper=lo
                observations.append({"source":key,"ipm":[lo,upper]})
            if len(observations)!=len(old["observations"]):continue
            F,weighted=recalc(observations,locked)
            tag="reviewed_lexeme_frequency_ready_pending_complete_model_pool";states[tag]+=1
            out.append({"scope":a["archive_id"],"word":w,"family":a["family"],"language":"fr","first_component":a["first_documented_component"],
                "lexeme":a["lexeme"],"sense":a["sense"],"result":tag,"reason":reason,"dictionary":url,
                "source_line":line,"source_row":row,"source_lexeme_ipm":str(ipm),"source_archive_sha256":PINS["fr"],
                "F":F,"weighted_ipm":weighted,"lexeme_ipm_by_source":observations,
                "sense_ipm":None,"model_pool_closed":False,"representative_approved":False})
    rec={"status_counts":dict(states),"ledger_sha256":dump(work/"fr-exact-lexeme-model-frequency.jsonl.gz",out),"production_changed":False}
    (work/"fr-exact-lexeme-model-frequency-receipt.json").write_text(json.dumps(rec,indent=2,sort_keys=True)+"\n")
    print(rec,flush=True)

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for x in ("work","base","overlay","repo","fr"):p.add_argument("--"+x,type=Path,required=True)
    a=p.parse_args();run(a.work,a.base,a.overlay,a.repo,a.fr)
