"""Bind only independently unambiguous Italian wordforms in the original subtitle release."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_DOWN
from hashlib import sha256
from pathlib import Path
import gzip,json,re,tarfile
from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from reconstruct_hermit_lookup_pipeline import go,TRACK
from replay_italian_original_subtitle_frontier_lexical_contexts import SIZES as NOUNS
from replay_italian_original_subtitle_predicate_frontier import SIZES as PREDICATES
PREDICATE_POS={"restringere":"verb","degnamente":"adv"}
MORPH={"adj":"ADJ:","verb":"VER:","adv":"ADV:","noun":"NOUN-"}
from replay_italian_2018_subtitle_lexical_contexts import ETAG
from reconcile_itwac_unique_lemma_scope import ARCHIVE_PIN,MORPH_PIN
from bind_italian_open_subtitle_context_lanes import SID
from verify_english_gcide_first_models import load
from review_frequency_model_frontier import recalc

def run(w,base,repo,pkg,wheel,src,native,morph,predicate=False):
    if (digest(base),digest(morph))!=(BASE_LOCK,ARCHIVE_PIN):raise ValueError("archive or independent morphology identity changed")
    sizes=PREDICATES if predicate else NOUNS
    pose={w:(PREDICATE_POS.get(w,"adj") if predicate else "noun") for w in sizes}
    source="opus2018-it-open-predicate-frontier-contexts-receipt.json" if predicate else "opus2018-it-open-noun-frontier-contexts-receipt.json"
    output="italian-original-subtitle-frontier-predicate-frequencies" if predicate else "italian-original-subtitle-frontier-noun-frequencies"
    field="dedicated_typed_context_target_forms" if predicate else "dedicated_noun_scope_target_forms"
    op=json.loads((w/source).read_text())
    if (not op["full_range_done"] or op["exact_source_etag"]!=ETAG or op["verified_unique_films_so_far"]!=55829):
        raise ValueError("complete exact original Italian XML range must be proved")
    with tarfile.open(morph,"r:gz") as a:
        rows=a.extractfile("current_version/morph-it_048.txt").read()
    if sha256(rows).hexdigest()!=MORPH_PIN:raise ValueError("original independent morphology coverage changed")
    known=defaultdict(list); n0={q for w0,v in sizes.items() for q in (w0,v[2]) if q}
    for i,b in enumerate(rows.decode("latin1").splitlines(),1):
        v=b.split("\t")
        if len(v)==3 and v[0] in n0:known[v[0]].append([i,*v])
    exclusive=defaultdict(dict);holds=Counter()
    for w0,t in sizes.items():
        for form in [_ for _ in (w0,t[2]) if _]:
            v=known[form]
            if not v or not all(z[2]==w0 and z[3].startswith(MORPH[pose[w0]]) for z in v):
                holds["missing_or_competing_independent_nominal_form"]+=1;continue
            total=op[field].get(form)
            source=op["observed_token_accounting"].get(form)
            if not source or source[0]!=source[1] or not total or not 0<total<=source[0]:
                holds["no_positive_context_or_unmatched_literal_form_count"]+=1;continue
            exclusive[w0][form]=[total,v]
    if not exclusive:raise ValueError("no source proof")
    from reconcile_itwac_unique_lemma_scope import MODERN_PIN
    if digest(native)!=MODERN_PIN:raise ValueError("independent Italian lexical edition changed")
    exp=re.compile(rb'"word"\s*:\s*"(?:'+b"|".join(sorted(re.escape(x.encode()) for x in exclusive))+rb')"')
    head=defaultdict(list)
    with gzip.open(native,"rb") as f:
        for n,b in enumerate(f,1):
            if not exp.search(b):continue
            r=json.loads(b);u=r.get("word")
            if u not in exclusive or r.get("lang_code")!="it" or r.get("pos")!=pose[u]:continue
            senses=[i for i,s in enumerate(r.get("senses",())) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if senses:head[u].append([n,sha256(b).hexdigest(),senses])
    if n!=624122:raise ValueError("independent Italian lexical edition partially read")
    lock=json.loads((w/"subtitle-raw-surface-audit-receipt.json").read_text())["public_sources"]["2018-it"]
    TRACK["it"].update(exclusive.keys())
    m=go("it","2018",pkg,wheel,src,repo,lock)
    if m["source"]!=SID or not m["byte_identical_uncleaned"]:raise ValueError("exact original lookup procedure does not match")
    config={z["id"]:z for z in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    ledger={a["scope"]:a for a in load(w,"integrated-model-scope-evidence","scope_sha256")}
    out=[]
    with sql(base) as d:
        for word,selected in sorted(exclusive.items()):
            i=sizes[word][0];j="et11:membership:"+i
            a=ledger[j]
            if ((a["language"],a["word"])!=("it",word) or a["authority"] not in {"exact_confirmed_archive_scope","prior_owner_working_scope"}
                or a["role"] not in {"member","representative"} or not a["documented_model"]):
                raise ValueError("word must have an exact previously accepted working reading")
            if len(head[word])!=1:holds["multiple_or_missing_current_noun_lexeme"]+=1;continue
            h=m["heads"][word]
            h0=h["historical_intermediate"];h1=h["approved_cleaned"]
            if not h0 or not h1 or h0[-1]!=h1[-1]:holds["exact_original_aggregate_not_reproduced"]+=1;continue
            used={w0:n for _,w0,n in h["original_contributors"]}
            valid={k:v for k,v in selected.items() if 0<v[0]<=used.get(k,0)}
            if not valid:holds["typed_context_outside_locked_lemma_preimage"]+=1;continue
            n=sum(v[0] for v in valid.values())
            low=float((Decimal(n)*1_000_000/m["original_actual_denominator"]).quantize(Decimal(".000001"),rounding=ROUND_DOWN))
            payload,=d.execute("SELECT payload FROM spelling_frequency WHERE language='it' AND word=? AND mode='exact'",(word,)).fetchone()
            obs=[]
            for z in json.loads(payload)["observations"]:
                s=z["source"];u=None if any(t["match"]!="exact" for t in z["hits"]) else z["upper_IPM"]
                if s==SID:
                    xx=[q["ipm"] for q in z["hits"] if q["spelling"]==word and q["match"]=="exact"]
                    if h1[-1] not in xx or u is not None and low>u:raise ValueError("exact nominal tokens not in approved original spelling")
                obs.append(dict(source=s,ipm=[low if s==SID else 0,u]))
            f,ipm=recalc(obs,config)
            out.append(dict(scope=j,language="it",family=a["family"],word=word,lexeme=a["lexeme"],sense=a["sense"],
                first_component=a["documented_first_component"],model=a["documented_model"],F=f,weighted_ipm=ipm,ipm_by_source=obs,
                reference=["https://object.pouta.csc.fi/OPUS-OpenSubtitles/v2018/xml/it.zip",a["evidence_locators"][0]["source"]],
                **({"original_morphological_predicate_only_surface_loci":valid,"independent_unique_modern_PoS":head[word][0],"grammatical_category":pose[word]}
                   if predicate else {"original_morphological_noun_only_surface_loci":valid,"independent_unique_modern_noun":head[word][0]}),
                normalized_exact_source_lemma_denominator=m["original_actual_denominator"],
                exact_raw_context_occurrence_floor=n,no_single_sense_freq_is_asserted=True,production_changed=False))
    num="exact_scoped_Italian_original_predicate_lower_frequency_profiles" if predicate else "exact_scoped_Italian_original_noun_lower_frequency_profiles"
    p=dict(**{num:len(out)},
        original_source_titles_verified=op["verified_unique_films_so_far"],held_by_method=dict(holds),
        production_changed=False,output_sha256=dump(w/(output+".jsonl.gz"),out))
    (w/(output+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for s in ("work","base","repo","pkg","wheel","src","native","morph"):p.add_argument("--"+s,type=Path,required=True)
    p.add_argument("--predicate",action="store_true")
    q=p.parse_args();run(q.work,q.base,q.repo,q.pkg,q.wheel,q.src,q.native,q.morph,q.predicate)
