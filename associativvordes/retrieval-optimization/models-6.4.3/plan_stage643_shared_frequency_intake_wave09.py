"""Plan, but do not assign, original-corpus proofs for frequency-ready records."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from hashlib import sha256
import math
from pathlib import Path
import gzip,json,sqlite3
from audit_stage643_med_short_routes import DB_PIN,key,payload,EXCLUSIONS
from audit_stage643_short_latin_lookup import lines

BLOCKER_PIN="8ce0074a02948b4d34e2357cf64b2f14803a1394ca19b400bf4ea9adfa75381f"
SOURCE_LOCK_PIN="d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79"
ROUTES={
 "en/bnc-clean2.lemmatized_spacy_ipm6.json":"original_token_pos_then_lexical_head",
 "en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json":"exact_lemma_single_publisher_head_required",
 "fr/lexique383.livres.lemma.cleaned_ipm6.json":"original_book_lemma_pos_then_lexical_head",
 "es/corpes_xxi.lemma.cleaned_ipm6.json":"original_or_pinned_replay_lemma_pos_then_lexical_head",
 "de/dlexdb.lemma.cleaned_ipm6.json":"case_resolved_original_lemma_then_lexical_head",
 "ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json":"original_national_lemma_pos_then_lexical_head",
 "ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json":"original_web_lemma_pos_then_lexical_head",
 "it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json":"exact_lemma_single_publisher_head_required",
}
HOLD_WORDS={
 "it":{"memorandum","gratificare","retrospettivo"},
 "de":{"reklamieren","rezession","sukzession","progression","exzess"},
 "en":{"perjury","effluent","dormitive","dormer","impugn","erratum","malevolent","malefactor","expedite"},
 "fr":{"audiométrie","oculomoteur","prémonitoire","pédicure","numérique","réclamer","énumération","contractuel","fluctuer","pacifier","hétérozygote","accroissement","description","intangible"},
 "es":{"péndulo","reescribir","dental","rectitud","interrupción","conmemoración"},
 "ru":{"дистрибутивный","сектор","диверсия","ё","экспортёр","импортёр","реформа","юриспруденция","монокль","координатор","курсор","инспекция","рецессия","концессия","деградация"},
}

def proof_candidates(word,obs):
    """Use only the exact frozen spelling cap: no lower bound assigned here."""
    for e in obs:
        sid=e["source"];route=ROUTES.get(sid)
        if not route or not e["hits"]:
            continue
        hits=[h for h in e["hits"] if h["match"]=="exact" and h["spelling"]==word and type(h["ipm"]) in (int,float)
              and math.isfinite(h["ipm"]) and h["ipm"]>0]
        if len(hits)!=1 or len(e["hits"])!=1:
            continue
        yield sid,route,hits[0]

def run(work,blockers,base,source_lock,out):
    payload(base,DB_PIN); config=json.loads(payload(source_lock,SOURCE_LOCK_PIN))
    locked={s["id"]:s["sha256"] for s in config["sources"]}
    if not ROUTES.keys()<=locked.keys():
        raise ValueError("unapproved frequency source")
    pending={}
    for g in map(json.loads,payload(blockers,BLOCKER_PIN,True).splitlines()):
        if g["first_actual_blocker"]!="original_lexeme_frequency_unresolved":
            continue
        scopes=g["scopes_awaiting_typed_frequency_proof"]
        if not scopes:
            raise ValueError("frequency blocker without pending exact scopes")
        for i in scopes:
            if i in pending:
                raise ValueError("scope appears in two archived frequency cases")
            pending[i]=g
    excluded={(k,key(w)) for k,ws in HOLD_WORDS.items() for w in ws}
    for path in EXCLUSIONS:
        with gzip.open(work/path,"rt") as f:
            excluded.update((r["language"],key(r["word"])) for r in map(json.loads,f))
    counts=Counter(); atlas=defaultdict(list); touched=set()
    with sqlite3.connect(base.resolve().as_uri()+"?mode=ro&immutable=1",uri=True) as db:
        for i,g in sorted(pending.items()):
            r=db.execute("select language,word,family,lexeme_id,sense_id,status,payload from archival_diagnostic where id=? and split='development'",(i,)).fetchone()
            if not r or r[0]!=g["language"] or r[5]!="derivative_working_only":
                counts["not_eligible_development_entry"]+=1
                continue
            la,w,f,lex,sense,_,m=r; meta=json.loads(m)
            if (la,key(w)) in excluded or meta.get("source_status")!="confirmed":
                counts["held_or_not_confirmed"]+=1
                continue
            q=db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(la,w)).fetchone()
            if not q:
                counts["no_frozen_exact_spelling_row"]+=1
                continue
            m=json.loads(q[0])
            if (m["mode"],m["language"],m["word"],m["sense_IPM_certified"])!=("exact",la,w,False):
                raise ValueError("wrong frozen spelling evidence")
            dests=list(proof_candidates(w,m["observations"]))
            if not dests:
                counts["no_supported_positive_exact_spelling_route"]+=1
                continue
            touched.add(i)
            for sid,route,h in dests:
                atlas[sid,la,w].append(dict(scope=i,family=f,lexeme=lex,sense=sense,archive_model=g["old_model"],
                        model_keys=g["model_keys"],sole_pending_frequency_scope=len(g["scopes_awaiting_typed_frequency_proof"])==1,
                        required_proof=route,frozen_aggregate_spelling_ipm_hint=h["ipm"],row_rank_hint=h["rank"]))
    groups=defaultdict(list)
    for (sid,la,w),rs in atlas.items():
        groups[sid].append(dict(language=la,word=w,recipient_scopes=rs,never_share_without_pos_head_and_sense_review=True))
    output=[]
    for sid,b in groups.items():
        b.sort(key=lambda t:(-sum(r["sole_pending_frequency_scope"] for r in t["recipient_scopes"]),-len(t["recipient_scopes"]),t["word"]))
        n=sum(sum(r["sole_pending_frequency_scope"] for r in x["recipient_scopes"]) for x in b)
        output.append(dict(source=sid,source_lock_sha256=locked[sid],word_queries=b,possible_sole_scope_routes=n,automatic_allocations=False))
    output.sort(key=lambda a:(-a["possible_sole_scope_routes"],-len(a["word_queries"]),a["source"]))
    raw=lines(output); out.mkdir(parents=True,exist_ok=True)
    (out/"stage643-shared-frequency-intake.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    c=dict(source_coverage=[dict(source=r["source"],distinct_spelling_queries=len(r["word_queries"]),sole_pending_scope_routes=r["possible_sole_scope_routes"]) for r in output],
       frozen_blocker_sha256=BLOCKER_PIN,frozen_source_lock_sha256=SOURCE_LOCK_PIN,output_sha256=sha256(raw).hexdigest(),
       total_pending_scopes=len(pending),scopes_with_any_suitable_frozen_spelling_hint=len(touched),
       missing_or_held=dict(counts),unique_source_spelling_queries=len(atlas),individual_routes=sum(map(len,atlas.values())),
       frequency_allocations=0,model_assignments=0,membership_changes=0,production_changed=False,protected_scores_accessed=False)
    (out/"stage643-shared-frequency-intake-receipt.json").write_text(json.dumps(c,sort_keys=True,indent=2)+"\n")
    print(c)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","blockers","base","source-lock","out"):
        p.add_argument("--"+n,type=Path,required=True)
    run(**vars(p.parse_args()))
