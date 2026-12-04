"""Apply independently reviewed directed chains and verified lemma-list singleton floors.

Historical graph edges are only hypotheses until exact reading controls are reviewed.
The scope remains development-only and no membership, sense frequency or global
completeness is inferred from a spelling match.
"""
from pathlib import Path
from collections import Counter, defaultdict
from hashlib import sha256
import json, gzip, math, sqlite3, zipfile
from apply_stage643_incremental_frequency_delta import derive as previous, PACKET as FREQ14
from integrate_stage643_development_ledger import NAME as LEDGER, TRIAGE, cap_from_base
from apply_stage643_audit_ledger_representatives import PACKET as FREQ44
from register_stage643_working_representatives import NAME as OLD0
from select_stage643_observed_representatives import obj, read, ALLOWED
from inventory_model_frequency_scopes import digest
from model_frequency_proof_gate import select, bounds
from load_stage643_reconciled_development import load_development_overlay, load_en_es_it_development
from load_stage643_reconciled_frequency import load_lexical_frequencies, load_en_it_floors
from load_stage643_reviewed_model_batches import load_model_batches
from load_stage643_reviewed_frequency_batches import load_frequency_batches
from load_stage643_archive_frequency_floor import load as archived_original_floors
PACKET="stage643-directed-formation-and-head-frequency-20261204.json"

REVIEWED_FREQUENCY_EVIDENCE = {
    "corpes":"archived_corpes_pos_lexical_floor",
    "lexique":"archived_lexique_original_pos_lexical_floor",
    "unigram":"archived_en_it_native_unigram_lexical_floor",
    "bnc_literal":"archived_bnc_literal_tagged_wordform_floor",
    "bnc_context":"archived_bnc_context_guarded_attested_token_floor",
    "ru_dual_pos":"archived_rnc_and_ruwac_pos_lexical_floors",
    "dlex_literal":"archived_dlexdb_literal_case_lemma_floor",
}

HEAD_PACKET="stage643-archived-native-head-frequency-20261204.json"
RECOVERED_PACKET="stage643-recovered-formation-cohort-20261204.json"
RECOVERED_FREQ="stage643-recovered-native-head-frequency-20261204.json"
GERMAN_PACKET="stage643-german-original-formation-20261204.json"
GERMAN_FREQ="stage643-german-original-head-frequency-20261204.json"
GERMAN_SOURCE="german-original.gz"
GERMAN_SOURCE_SHA256="3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe"

def german_original_records(path, words):
    """One exact, source-locked scan of the original German Wiktextract.

    Casefold is used only for candidate retrieval and ambiguity screening.
    Membership, model and lexical frequency are never inferred from casefold.
    """
    import re
    if digest(path)!=GERMAN_SOURCE_SHA256:raise ValueError("original German source changed")
    words={word.casefold() for word in words};out=defaultdict(list)
    head=re.compile(br'^\{"word":\s*("(?:[^"\\]|\\.)*")')
    n=0
    with gzip.open(path,"rb") as f:
        for n,raw in enumerate(f,1):
            h=head.match(raw)
            if h and json.loads(h[1]).casefold() not in words:continue
            q=json.loads(raw)
            if q.get("lang_code")!="de" or q.get("word","").casefold() not in words:continue
            out[q["word"].casefold()].append((n,sha256(raw.rstrip(b"\n")).hexdigest(),q))
    if n!=1344153:raise ValueError("German source row count changed")
    return out


def archived_head_frequencies(w, reviewed, pending, used, base_packet, archived, db=None,
                              frequency_zip=None, dictionary_zip=None, packet_name=HEAD_PACKET, german_records=None):
    """Apply raw, native lemma observations only to a reviewed lexical head.

    Separate reading identity, one-head dictionary evidence, and corpus
    observations; other sources retain their previous unknown bounds.
    Works for all admitted model members, not just singleton nominees.
    """
    p=obj(w,packet_name)
    german=p["dictionary_archive"]==GERMAN_SOURCE
    dictionary_lock=GERMAN_SOURCE_SHA256 if german else base_packet["source_locks"][p["dictionary_archive"]]
    if german and (packet_name!=GERMAN_FREQ or p["dictionary_entry"]!=GERMAN_SOURCE or p["source_scan"]["source_rows"]!=1344153 or p["source_scan"]["source_sha256"]!=GERMAN_SOURCE_SHA256):
        raise ValueError("German frequency source census changed")
    if (p["schema"] not in ("stage643-archived-native-head-frequency/1","stage643-archived-native-head-frequency/2")
        or p["base_sha256"]!=base_packet["base_sha256"]
        or p["archive_sha256"]!=base_packet["source_locks"]["Interal_locked_frequency.zip"]
        or p["dictionary_archive_sha256"]!=dictionary_lock
        or p["allocation"]!="lexeme_not_sense" or p["production_changed"]
        or p["global_representative_certified"]):
        raise ValueError("archived head proof source lock drift")
    cfg=p["source_config"]
    native={"native lemma unigrams","Lexique lemma field","dictionary of lexical frequencies","cleaned corpus lemma list","lem.tsv","native lemma list","LeXiK lemma field"}
    # These are the approved category weights, after renormalizing only
    # languages lacking categories. No word-level renormalization.
    expected={"en": {"web":(1/3,1)}, "es":{"normative":(3/7,1),"mixed":(1/7,2)},
              "fr":{"normative":(1/3,1),"web":(1/3,2)}, "it":{"web":(1/2,1)},
              "de":{"normative":(1/3,2),"web":(1/3,1)},"ru":{"normative":(1/3,1),"web":(1/3,1)}}
    for s,c in cfg.items():
        wt,n=expected[s.split("/")[0]][c["category"]]
        if (len(c["sha256"])!=64 or c["lemmatization"] not in native
            or not math.isclose(c["weight"],wt,rel_tol=1e-12)
            or c["category_sources"]!=n):
            raise ValueError("unapproved source category")
    raw={}
    if frequency_zip is not None:
        if digest(frequency_zip)!=p["archive_sha256"]:raise ValueError("raw frequency archive changed")
        with zipfile.ZipFile(frequency_zip) as z:
            lock={s["id"]:s for s in json.loads(z.read("source-lock.json"))["sources"]}
            for s,c in cfg.items():
                b=z.read(s); a=lock[s]
                if sha256(b).hexdigest()!=c["sha256"] or any(a[k]!=c[k] for k in ("sha256","category","lemmatization")):
                    raise ValueError("raw lemma source drift")
                raw[s]=json.loads(b)
    captures=defaultdict(list)
    if dictionary_zip is not None:
        if digest(dictionary_zip)!=p["dictionary_archive_sha256"]:raise ValueError("dictionary archive drift")
        words={(reviewed[r["scope"]]["language"],r["word"]) for r in p["records"]}
        with zipfile.ZipFile(dictionary_zip) as z,gzip.GzipFile(fileobj=z.open(p["dictionary_entry"])) as f:
            for no,line in enumerate(f,1):
                q=json.loads(line);key=(q["language"],q["word"])
                if key in words and q["status"]=="captured":
                    captures[key].append((no,sha256(line.rstrip(b"\n")).hexdigest(),q))
    result={}
    for r in p["records"]:
        i=r["scope"];x=reviewed[i];lang=x["language"];word=x["word"]
        if (i not in pending or i in used or i in result or word!=r["word"]
            or x["authority"] not in ALLOWED or x.get("owner_derivative_rank_exclusion")
            or x.get("role")=="base" or not x["documented_model"] or x.get("frequency_F") is not None):
            raise ValueError("frequency record is not a pending exact lexical head: "+i)
        pos=r.get("POS","noun")
        if pos not in ("noun","verb","adj","adv") or x.get("POS",pos)!=pos:raise ValueError("lexical POS mismatch")
        heads=r["head_evidence"]
        if (not heads or len({h["edition"] for h in heads})!=len(heads)
            or not any(h["exact_slots"] for h in heads)
            or any(h["edition"] not in {"en",lang} or h["line"]<=0 or len(h["sha256"])!=64 for h in heads)):
            raise ValueError("missing exact dictionary head control")
        gloss=x.get("gloss",x.get("archive_gloss"))
        if german:
            if lang!="de" or len(heads)!=1 or heads[0]["edition"]!="de" or len(heads[0]["exact_slots"])!=1:
                raise ValueError("German exact head scope drift")
            if german_records is not None:
                import re
                aa=german_records[word.casefold()]
                if len(aa)!=1:raise ValueError("competing normalized German head: "+word)
                no,h,a=aa[0];senses=a.get("senses",[])
                if a["word"]!=word or a.get("pos")!=pos or any("form-of" in s.get("tags",[]) or s.get("form_of") or s.get("alt_of") for s in senses):
                    raise ValueError("German exact lexical head changed")
                prose=a.get("etymology_text",a.get("etymology_texts",[]));prose=" ".join(prose) if isinstance(prose,list) else prose
                if len(set(re.findall(r"\[(\d+)\]",prose or "")))>1:raise ValueError("multiple numbered German etymologies")
                slots=[j for j,s in enumerate(senses) if gloss in s.get("glosses",[])]
                if heads!=[dict(edition="de",line=no,sha256=h,exact_slots=slots)]:raise ValueError("German frequency locator changed: "+i)
        elif dictionary_zip is not None:
            actual=[]
            for no,h,q in captures[lang,word]:
                aa=q["articles"]
                if len(aa)!=1 or aa[0]["article"]["pos"]!=pos:
                    raise ValueError("multiple or non-noun head")
                senses=aa[0]["article"].get("senses",[])
                if any("form-of" in s.get("tags",[]) or s.get("form_of") or s.get("alt_of") for s in senses):
                    raise ValueError("competing form reading")
                slots=[j for j,s in enumerate(senses) if gloss in s.get("glosses",[])]
                actual.append(dict(edition=q["edition"],line=no,sha256=h,exact_slots=slots))
            if actual!=heads:raise ValueError("archived dictionary evidence mismatch: "+i)
        obs=r["observations"]; seen=set();cats=defaultdict(list)
        if not obs:raise ValueError("no raw positive source rows")
        for o in obs:
            s=o["source"];c=cfg[s];v=o["ipm"]
            if s in seen or not s.startswith(lang+"/") or not o["rank"].isdigit() or not isinstance(v,(float,int)) or isinstance(v,bool) or v<=0:
                raise ValueError("invalid lemma row")
            seen.add(s);cats[c["category"]].append((c,v))
            if raw and raw[s].get(o["rank"])!={word:v}:raise ValueError("original lemma row changed")
        floor=math.fsum(cs[0][0]["weight"]*min(100,100*math.log1p(math.fsum(v for c,v in cs)/cs[0][0]["category_sources"])/math.log(301)) for cs in cats.values())
        lo,hi=bounds(r["F"])
        if not math.isclose(floor,lo,abs_tol=1e-10,rel_tol=1e-12):raise ValueError("category order or F floor drift")
        if db is not None:
            q={**x,"base_status":x.get("base_status",x.get("old_status")),"gloss":gloss}
            sp=archived(db,q); observations={o["source"]:o for o in sp["observations"]}
            if not math.isclose(hi,cap_from_base(sp),abs_tol=1e-9,rel_tol=1e-12):raise ValueError("spelling cap changed")
            for o in obs:
                s=o["source"];c=cfg[s];a=sp["categories"][c["category"]]
                if (s not in a["sourceIds"] or len(a["sourceIds"])!=c["category_sources"]
                    or not math.isclose(a["weight"],c["weight"],rel_tol=1e-12)
                    or observations[s]["hits"]!=[dict(ipm=o["ipm"],match="exact",rank=o["rank"],spelling=word)]):
                    raise ValueError("catalog lemma row or category changed")
        result[i]=r["F"]
    return result

def recovered_formation_records(w, reviewed, triage, pending, base_packet, archived,
                                db=None, dictionary_zip=None, historical_zip=None, packet_name=RECOVERED_PACKET, german_records=None):
    """Replay separately reviewed exact readings, never a spelling-to-model guess."""
    from bind_direct_archive_formations import normal
    p=obj(w,packet_name)
    if (p["schema"]!="stage643-recovered-formation-cohort/1" or p["base_sha256"]!=base_packet["base_sha256"]
        or p["source_digests"]!=base_packet["source_digests"] or p["automatic_membership_changes"]
        or p["production_changed"] or p["global_inventory_certified"]):raise ValueError("recovered cohort lock drift")
    paths={"Interal_6.4_batch_review.zip":dictionary_zip,"Interal_6.4_final_provenance_2.zip":historical_zip}
    if p["source_locks"]["Interal_6.4_batch_review.zip"]!=base_packet["source_locks"]["Interal_6.4_batch_review.zip"]:raise ValueError("dictionary lock drift")
    wanted=defaultdict(set)
    for q in p["records"]:
        c=q["source_capture"];wanted[c["archive"],c["entry"]].add(c["line"])
        for h in q["historical_sources"]:wanted[h["archive"],h["entry"]].add(h["record_line"])
    actual={}
    if packet_name==GERMAN_PACKET:
        if p["source_locks"][GERMAN_SOURCE]!=GERMAN_SOURCE_SHA256 or p["source_artifact_id"]!=15495619991:
            raise ValueError("German original source lock drift")
        if german_records is not None:
            for rs in german_records.values():
                for no,h,a in rs:
                    if no in wanted[GERMAN_SOURCE,GERMAN_SOURCE]:
                        actual[GERMAN_SOURCE,GERMAN_SOURCE,no]=(h,dict(language="de",word=a["word"],edition="de",line=no,raw_sha256=h,raw_article=a))
    for name,path in paths.items():
        if path is None:continue
        if digest(path)!=p["source_locks"][name]:raise ValueError("recovered archive changed")
        with zipfile.ZipFile(path) as z:
            for (a,e),lines in wanted.items():
                if a!=name:continue
                with gzip.GzipFile(fileobj=z.open(e)) as f:
                    for no,line in enumerate(f,1):
                        if no in lines:actual[a,e,no]=(sha256(line.rstrip(b"\n")).hexdigest(),json.loads(line))
    def source(c,no):
        if (c["archive_sha256"]!=p["source_locks"][c["archive"]] or no<=0 or c["original_line"]<=0
            or len(c["record_sha256"])!=64 or len(c["raw_sha256"])!=64 or not c["etymology"]):raise ValueError("invalid recovered locator")
        if c["archive"]==GERMAN_SOURCE:
            if packet_name!=GERMAN_PACKET or c["entry"]!=GERMAN_SOURCE or c["edition"]!="de" or c["raw_sha256"]!=c["record_sha256"] or c["line"]!=c["original_line"]:
                raise ValueError("invalid German original locator")
            if german_records is None:return None
        elif paths[c["archive"]] is None:return None
        h,d=actual[c["archive"],c["entry"],no]
        if h!=c["record_sha256"] or d["edition"]!=c["edition"]:raise ValueError("recovered record changed")
        return d
    def prose(a):
        v=a.get("etymology_text",a.get("etymology_texts",[]));return " ".join(v) if isinstance(v,list) else v
    added={}
    for q in p["records"]:
        i=q["scope"];g,t=triage[i];c=q["source_capture"]
        if (i in reviewed or i not in pending or (g["family"],g["language"],t["word"],g["archival_group"])!=(q["family"],q["language"],q["word"],q["old_model"])
            or pending[i]["old_model"]!=q["old_model"] or q["base_status"] not in ("derivative_working_only","owner_scope_retained")
            or q["source_status"]!="confirmed" or q["authority"]!=("prior_owner_working_scope" if q["base_status"]=="owner_scope_retained" else "exact_confirmed_archive_scope")
            or q["role"]=="base" or q["membership_changed"] or q["frequency_transferred"] or not q["development_only"] or q["frequency_F"] is not None
            or not q["decision_reason"] or not q["documented_first_component"]):raise ValueError("recovered scope not admitted: "+i)
        prefix="stage643:model:"+q["family"].split(":")[-1]+":"+q["language"]+":"
        if not q["documented_model"].startswith(prefix):raise ValueError("wrong model namespace")
        if q["donor_scope"] is not None:
            d=reviewed[q["donor_scope"]]
            if (d["family"]!=q["family"] or d["authority"] not in ALLOWED or d.get("role")=="base" or d.get("owner_derivative_rank_exclusion")
                or d["documented_model"].split(":",4)[-1]!=q["documented_model"].split(":",4)[-1] or d["documented_first_component"]!=q["documented_first_component"]):raise ValueError("historical donor mismatch")
        if c["POS"]!=q["POS"] or normal(q["gloss"]) not in {normal(s) for s in c["glosses"]}:raise ValueError("recovered gloss drift")
        d=source(c,c["line"])
        if d is not None:
            if (d["language"],d["word"])!=(q["language"],q["word"]):raise ValueError("recovered native identity drift")
            aa=[dict(article=d["raw_article"],raw_sha256=d["raw_sha256"],line=d["line"])] if "raw_article" in d else d["articles"]
            aa=[x["article"] for x in aa if x["raw_sha256"]==c["raw_sha256"] and x["line"]==c["original_line"]]
            if len(aa)!=1:raise ValueError("recovered article locator ambiguous")
            a=aa[0];sense=a["senses"][c["slot"]]
            if (a["pos"]!=q["POS"] or sense.get("glosses",[])!=c["glosses"] or sense.get("form_of") or sense.get("alt_of") or prose(a)!=c["etymology"]):raise ValueError("recovered native reading changed")
        for h in q["historical_sources"]:
            d=source(h,h["record_line"])
            if d is not None:
                a=d["article"]
                if (d["raw_sha256"]!=h["raw_sha256"] or d["line"]!=h["original_line"] or a["word"]!=h["word"] or a["pos"]!=h["pos"] or prose(a)!=h["etymology"] or [s.get("glosses",[]) for s in a.get("senses",[])]!=h["glosses"]):raise ValueError("historical article drift")
        bounds([0,q["spelling_upper_F"]])
        if db is not None and not math.isclose(cap_from_base(archived(db,q,q["old_model"])),q["spelling_upper_F"],abs_tol=1e-9,rel_tol=1e-12):raise ValueError("recovered cap drift")
        x={**q,"evidence_lane":"recovered_exact_native_formation_cohort"};reviewed[i]=added[i]=x
    return added

def derive(w,base=None,frequency_zip=None,dictionary_zip=None,historical_zip=None,german_original=None,eight_overlay=None,eight_frequency=None,eight_en_es_it=None,eight_en_it_frequency=None,reviewed_model_packets=None,reviewed_frequency_packets=None,archived_frequency_packet=None):
    stats,models,groups=previous(w,base)
    p=obj(w,PACKET);ledger=obj(w,LEDGER);pins=ledger["source_digests"]
    if p["base_sha256"]!=ledger["base_sha256"] or p["source_digests"]!=pins or p["production_changed"] or p["global_representative_certified"]:raise ValueError("input lock drift")
    reviewed={x["scope"]:x for x in read(w,"integrated-reviewed-bindings",pins["reviewed"])}
    documented={x["model"]:x for x in read(w,"integrated-documented-formation-groups",pins["groups"])}
    for q in ledger["new_bindings"]:
        if q["scope"] in reviewed:raise ValueError("old delta collision")
        reviewed[q["scope"]]=q
    triage={q["scope"]:(g,q) for g in read(w,TRIAGE,pins["triage"]) if not g["contains_uninspected_non_development_scope"] for q in g["pending_development_readings"]}
    pending={i:g for g in groups for i in g["scopes_awaiting_current_formative_proof"]}
    freqpending={i for g in groups for i in g["scopes_awaiting_typed_frequency_proof"]}
    bymodel={r["model"]:r for r in models}
    basefreq={q["scope"]:q["F"] for n in (FREQ44,FREQ14) for q in obj(w,n)["records"]}
    priorcaps={x["scope"]:x["F_spelling_upper"] for x in obj(w,OLD0)["additional_spelling_caps"]}
    source=p["frequency_config"]["source"];cfg=p["frequency_config"]
    if cfg["category"]!="web" or cfg["category_sources"]!=1 or not math.isclose(cfg["weight"],1/3):raise ValueError("frequency method changed")
    raw=None
    if frequency_zip is not None:
        if digest(frequency_zip)!=p["source_locks"]["Interal_locked_frequency.zip"]:raise ValueError("frequency archive changed")
        with zipfile.ZipFile(frequency_zip) as z:
            b=z.read(source)
        if sha256(b).hexdigest()!=p["source_locks"][source]:raise ValueError("frequency source changed")
        raw=json.loads(b)
    def archived(db,q,old_model=None):
        a=db.execute("select family,language,word,lexeme_id,sense_id,role,model_id,split,status,payload from archival_diagnostic where id=?",(q["scope"],)).fetchone()
        if not a or a[:5]!=tuple(q[k] for k in ("family","language","word","lexeme","sense")) or a[5]=="base" or a[7:9]!=("development",q["base_status"]) or (old_model is not None and a[6]!=old_model):raise ValueError("exact archived identity changed")
        d=json.loads(a[-1])
        if d["source_status"]!="confirmed" or d["gloss"]!=q.get("gloss",q.get("archive_gloss")):raise ValueError("archival gloss or authority changed")
        return json.loads(db.execute("select payload from spelling_frequency where language=? and word=? and mode='exact'",(q["language"],q["word"])).fetchone()[0])
    db=None;new={};fq={};affected=set();archived_fq={};singleton_count=0
    try:
        if base is not None:
            if digest(base)!=p["base_sha256"]:raise ValueError("base changed")
            db=sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True)
        for q in p["formation_records"]:
            i=q["scope"];d=reviewed.get(q["donor_scope"]);g,t=triage[i]
            if i in reviewed or i not in pending or not d or d["authority"] not in ALLOWED or d.get("owner_derivative_rank_exclusion") or d.get("role")=="base":raise ValueError("scope or donor not admitted")
            if (g["family"],g["language"],t["word"],g["archival_group"])!=(q["family"],q["language"],q["word"],q["old_model"]) or (d["family"],d["language"],d["word"])!=(q["family"],q["language"],q["donor_word"]):raise ValueError("directed identity mismatch")
            if not d["documented_model"] or not d["documented_first_component"] or q["membership_changed"] or q["frequency_transferred"] or not q["development_only"] or q["source_status"]!="confirmed":raise ValueError("unscoped formation")
            if pending[i]["old_model"]!=q["old_model"] or q["base_status"] not in ("derivative_working_only","owner_scope_retained"):raise ValueError("archive pool mismatch")
            c=q["source_capture"]
            if c["kind"]=="exact_archived_dictionary_derivation":
                if c["archive"] not in p["source_locks"] or c["line"]<=0 or len(c["raw_sha256"])!=64 or len(c["record_sha256"])!=64 or not c["excerpt"] or q["donor_word"].casefold() not in c["excerpt"].casefold():raise ValueError("archived source locator invalid")
            elif c["kind"]=="exact_archived_suffix_template":
                if (c["archive"] not in p["source_locks"] or c["line"]<=0
                    or len(c["record_sha256"])!=64 or len(c["raw_sha256"])!=64
                    or [c["pin"],c["original_line"],c["raw_sha256"],c["slot"]] not in t["exact_literal_slots"]
                    or c["template"]!="suffix" or c["expansion"]!=q["donor_word"]+" + "+c["suffix"]
                    or not c["dictionary_url"].startswith("https://") or not c["historical_control"]):
                    raise ValueError("unproved exact suffix chain")
            elif c["kind"]=="etymdb_directed_edge_with_editorial_reading_control":
                if c["snapshot"] not in p["source_locks"] or c["edge"]["kind"]!="der(s)" or c["edge"]["parent"]==c["edge"]["child"] or not c["dictionary_url"].startswith("https://") or not c["reading_paraphrase"] or not q["decision_reason"]:raise ValueError("graph evidence missing exact reading control")
            else:raise ValueError("unknown formation source")
            hi=q["spelling_upper_F"];bounds([0,hi])
            if db is not None:
                exact=cap_from_base(archived(db,q,q["old_model"]))
                if hi<exact-1e-10 or hi>exact+1e-8:raise ValueError("spelling cap drift")
            x={**q,"documented_model":d["documented_model"],"documented_first_component":d["documented_first_component"],"authority":"prior_owner_working_scope" if q["base_status"]=="owner_scope_retained" else "exact_confirmed_archive_scope","frequency_F":None,"evidence_lane":"directed_formation_and_head_frequency_delta"}
            reviewed[i]=new[i]=x;affected.add(x["documented_model"])
        directed_count=len(new)
        recovered=recovered_formation_records(w,reviewed,triage,pending,p,archived,db,dictionary_zip,historical_zip)
        new.update(recovered);affected.update(x["documented_model"] for x in recovered.values())
        known_before_german=set(bymodel)|{x["documented_model"] for x in new.values()}
        german_records=None
        if german_original is not None:
            german_records=german_original_records(german_original,[r["word"] for n in (GERMAN_PACKET,GERMAN_FREQ) for r in obj(w,n)["records"]])
        german_forms=recovered_formation_records(w,reviewed,triage,pending,p,archived,db,packet_name=GERMAN_PACKET,german_records=german_records)
        new.update(german_forms);affected.update(x["documented_model"] for x in german_forms.values())
        german_new_models={x["documented_model"] for x in german_forms.values()}-known_before_german
        for n in p["frequency_records"]:
            k=n["model"];i=n["scope"];r=bymodel[k];q=r.get("conditional_representative");x=reviewed[i]
            if not q or r["working_representative"] or i in fq or i not in freqpending or q["F"] is not None or any(n[z]!=q[z] for z in ("scope","lexeme","sense","word","first_component")):raise ValueError("not a current unresolved singleton")
            if x["documented_model"]!=k or x["authority"] not in ALLOWED or x.get("owner_derivative_rank_exclusion") or n["allocation"]!="lexeme_not_sense" or n["source_sha256"]!=p["source_locks"][source] or n["source"]!=source or n["language"]!="en":raise ValueError("frequency identity drift")
            if not n["dictionary_review"]["url"].endswith("#English") or not n["dictionary_review"]["matching_reading_paraphrase"] or not n["working_scope_only"] or not n["development_only"]:raise ValueError("missing homonym check")
            lo,hi=bounds(n["F"])
            if n["ipm"]<=0 or not math.isclose(lo,(100/3)*min(1,math.log1p(n["ipm"])/math.log(301)),rel_tol=1e-12,abs_tol=1e-10):raise ValueError("frequency formula drift")
            if raw is not None and raw[n["rank"]]!= {n["word"]:n["ipm"]}:raise ValueError("source row drift")
            if db is not None:
                sp=archived(db,n);obs=next(x for x in sp["observations"] if x["source"]==source)
                if obs["hits"]!=[dict(ipm=n["ipm"],match="exact",rank=n["rank"],spelling=n["word"])] or not math.isclose(hi,cap_from_base(sp),abs_tol=1e-9,rel_tol=1e-12):raise ValueError("catalog source row or cap drift")
                if sp["categories"]["web"]["sourceIds"]!=[source] or not math.isclose(sp["categories"]["web"]["weight"],cfg["weight"]):raise ValueError("category drift")
            fq[i]=n["F"];affected.add(k)
        singleton_count=len(fq)
        archived_fq=archived_head_frequencies(w,reviewed,freqpending|new.keys(),basefreq.keys()|fq.keys(),
                         p,archived,db,frequency_zip,dictionary_zip)
        fq.update(archived_fq)
        affected.update(reviewed[i]["documented_model"] for i in archived_fq)
        recovered_fq=archived_head_frequencies(w,reviewed,freqpending|new.keys(),basefreq.keys()|fq.keys(),p,archived,db,frequency_zip,dictionary_zip,RECOVERED_FREQ)
        fq.update(recovered_fq);affected.update(reviewed[i]["documented_model"] for i in recovered_fq)
        german_fq=archived_head_frequencies(w,reviewed,freqpending|new.keys(),basefreq.keys()|fq.keys(),p,archived,db,frequency_zip,packet_name=GERMAN_FREQ,german_records=german_records)
        fq.update(german_fq);affected.update(reviewed[i]["documented_model"] for i in german_fq)
        eight=load_development_overlay(eight_overlay,db,archived,reviewed,groups) if eight_overlay is not None else {}
        eight_models={x["documented_model"] for x in eight.values()}-(bymodel.keys()|affected)
        reviewed.update(eight);new.update(eight);affected.update(x["documented_model"] for x in eight.values())
        eight_fq=load_lexical_frequencies(eight_frequency,eight,basefreq.keys()|fq.keys()) if eight_frequency is not None else {}
        fq.update(eight_fq)
        eight_more=load_en_es_it_development(eight_en_es_it,db,archived,reviewed,groups) if eight_en_es_it is not None else {}
        eight_more_models={x["documented_model"] for x in eight_more.values()}-(bymodel.keys()|affected)
        reviewed.update(eight_more);new.update(eight_more);affected.update(x["documented_model"] for x in eight_more.values())
        eight_more_fq=load_en_it_floors(eight_en_it_frequency,eight_more,basefreq.keys()|fq.keys()) if eight_en_it_frequency is not None else {}
        fq.update(eight_more_fq)
        further=load_model_batches(reviewed_model_packets,db,archived,reviewed,groups,w)
        further_models={x["documented_model"] for x in further.values()}-(bymodel.keys()|affected)
        reviewed.update(further);new.update(further);affected.update(x["documented_model"] for x in further.values())
        further_lanes={}
        further_fq=load_frequency_batches(reviewed_frequency_packets,further,basefreq.keys()|fq.keys(),provenance_by_scope=further_lanes)
        if further_fq.keys()!=further_lanes.keys() or not set(further_lanes.values())<=REVIEWED_FREQUENCY_EVIDENCE.keys():
            raise ValueError("reviewed frequency lane provenance missing or unsupported")
        fq.update(further_fq)
        if archived_frequency_packet is not None:
            extra, lanes = archived_original_floors(archived_frequency_packet,db,reviewed,freqpending|new.keys(),basefreq.keys()|fq.keys(),ALLOWED)
            further_fq.update(extra); further_lanes.update(lanes); fq.update(extra)
            affected.update(reviewed[i]["documented_model"] for i in extra)
    finally:
        if db is not None:db.close()
    basefreq.update(fq)
    rows=defaultdict(list)
    for x in reviewed.values():
        k=x.get("documented_model")
        if k in affected and x["authority"] in ALLOWED and not x.get("owner_derivative_rank_exclusion") and x.get("role")!="base":rows[k].append(x)
    new_models=sorted(affected-bymodel.keys());models=list(models)
    for k in new_models:
        x=rows[k][0]
        models.append(dict(model=k,family=x["family"],language=x["language"],archived_pool_ids=[],archived_scopes_retained=[],new_documented_scopes=[],working_representative=None,conditional_representative=None,status="unresolved_documented_frequency_or_membership",global_representative_certified=False))
    out=[];changed=[];removed=0;added=0
    for r in models:
        k=r["model"]
        if k not in affected:out.append(r);continue
        vals={};ranks=[]
        for x in rows[k]:
            i=x["scope"];f=basefreq.get(i,x.get("frequency_F"));cap=priorcaps.get(i,x.get("spelling_upper_F",100))
            f2=[f[0],min(f[1],cap)] if f is not None else [0,cap]
            vals[i]=(x,f2)
            ranks.append(dict(scope=i,lexeme=x["lexeme"],F=f2,model=k,confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=f is not None,excluded=False))
        proof=select(k,ranks,True);winner=proof["representative_scope"]
        rep=None;cond=None;status="unresolved_documented_frequency_or_membership"
        if winner:
            x,f=vals[winner];rep=dict(scope=winner,lexeme=x["lexeme"],sense=x["sense"],word=x["word"],first_component=x["documented_first_component"],F=f)
            status="selected_documented_subpool_pending_full_frontier"
            if r.get("status")=="selected_observed_frontier" and r.get("working_representative")==rep:status=r["status"]
        elif len(rows[k])==1:
            x=rows[k][0];cond=dict(scope=x["scope"],lexeme=x["lexeme"],sense=x["sense"],word=x["word"],first_component=x["documented_first_component"],F=basefreq.get(x["scope"],x.get("frequency_F")));status="sole_documented_derivative_frequency_not_confirmed"
        elif r.get("working_representative"):status="hold_new_documented_competitor"
        if r.get("working_representative") and not rep:removed+=1
        if not r.get("working_representative") and rep:added+=1
        extra=[x for x in rows[k] if x["scope"] in new]
        retained=set(documented.get(k,{}).get("archived_scopes_retained",[]))|set(r.get("archived_scopes_retained",[]))|{x["scope"] for x in rows[k]}
        pools=set(documented.get(k,{}).get("archived_pool_ids",[]))|set(r.get("archived_pool_ids",[]))|{x["old_model"] for x in extra}
        n={**r,"archived_scopes_retained":sorted(retained),"archived_pool_ids":sorted(pools),"new_documented_scopes":sorted(set(r.get("new_documented_scopes",[]))|{x["scope"] for x in extra}),"working_representative":rep,"conditional_representative":cond,"status":status,"global_representative_certified":False}
        if winner in fq:n["frequency_evidence"]="approved_lemma_list_with_single_head_dictionary_review"
        if winner in eight_fq:n["frequency_evidence"]="archived_rnc_or_ruwac_pos_with_lexical_head_review"
        if winner in eight_more_fq:n["frequency_evidence"]="archived_en_it_native_unigram_lexical_floor"
        if winner in further_fq:n["frequency_evidence"]=REVIEWED_FREQUENCY_EVIDENCE[further_lanes[winner]]
        changed.append(n);out.append(n)
    outgroups=[];seen=set();applied=set()
    for g in groups:
        forms=g["scopes_awaiting_current_formative_proof"];freq=g["scopes_awaiting_typed_frequency_proof"]
        add=[i for i in forms if i in new];rm=sorted((set(freq)|set(add))&fq.keys())
        seen.update(add);applied.update(rm)
        if add or rm:
            forms=[i for i in forms if i not in new];freq=sorted((set(freq)|set(add))-set(rm))
            status=g["first_actual_blocker"]
            if status in ("earliest_model_documentation_needed","original_lexeme_frequency_unresolved"):
                status="earliest_model_documentation_needed" if forms else "original_lexeme_frequency_unresolved" if freq else "all_archival_admitted_scopes_documented_global_horizon_not_proven"
            g={**g,"scopes_awaiting_current_formative_proof":forms,"scopes_awaiting_typed_frequency_proof":freq,"counts":{**g["counts"],"without_first_model":len(forms),"with_first_model_no_exact_F":len(freq)},"model_keys":sorted(set(g["model_keys"])|{new[i]["documented_model"] for i in add}),"first_actual_blocker":status,"priority_bounds_and_outside_counts_are_frozen_baseline":True}
        outgroups.append(g)
    if seen!=new.keys() or applied!=fq.keys() or len(out)!=len(models) or len(outgroups)!=4362 or sum(g["counts"]["total_retained"] for g in outgroups)!=8224:raise ValueError("scope loss")
    result={**stats,"documented_scope_count":stats["documented_scope_count"]+len(new),"directed_formation_certificates":directed_count,"recovered_formation_certificates":len(recovered),"recovered_native_frequency_certificates":len(recovered_fq),"recovered_new_bound_models":len(new_models)-len(german_new_models)-len(eight_models)-len(eight_more_models)-len(further_models),"german_original_new_bound_models":len(german_new_models),"german_original_formation_certificates":len(german_forms),"german_original_head_frequency_certificates":len(german_fq),"german_original_source_replayed":german_records is not None,"total_bound_models":len(models),"new_bound_models":len(models)-stats["existing_bound_models"],"single_head_frequency_certificates":singleton_count,"archived_native_head_frequency_certificates":len(archived_fq),"newly_selected_working_representatives":added,"withdrawn_working_representatives":removed,"working_representatives":sum(bool(r.get("working_representative")) for r in out),"conditional_representatives":sum(bool(r.get("conditional_representative")) for r in out),"unselected":sum(not r.get("working_representative") for r in out),"without_even_conditional_candidate":sum(not r.get("working_representative") and not r.get("conditional_representative") for r in out),"first_blocker_counts":dict(Counter(g["first_actual_blocker"] for g in outgroups)),"global_representatives_certified":0,"production_changed":False}
    if eight_overlay is not None:
        result.update(eight_overlay_new_bindings=len(eight),eight_overlay_new_models=len(eight_models),eight_overlay_freq_allocations=len(eight_fq))
    if eight_en_es_it is not None:
        result.update(eight_en_es_it_new_bindings=len(eight_more),eight_en_es_it_new_models=len(eight_more_models),eight_en_it_frequency_allocations=len(eight_more_fq))
    if reviewed_model_packets:
        result.update(reviewed_model_packet_bindings=len(further),reviewed_model_packet_new_models=len(further_models))
    if reviewed_frequency_packets or archived_frequency_packet is not None:
        result.update(reviewed_frequency_packet_allocations=len(further_fq))
    rawcaps=development_caps(w,base)
    rankcaps={**rawcaps,**{i:min(rawcaps.get(i,100),v) for i,v in priorcaps.items()}}
    out,extra_rank,incompatible=refine_documented_rank(w,out,reviewed,basefreq,rankcaps)
    result["additional_rank_proofs_from_development_caps"]=extra_rank
    result["development_spelling_caps"]=len(rawcaps)
    result["development_cap_conflicts"]=incompatible
    result["newly_selected_working_representatives"]+=extra_rank
    result["working_representatives"]=sum(bool(r.get("working_representative")) for r in out)
    result["conditional_representatives"]=sum(bool(r.get("conditional_representative")) for r in out)
    result["unselected"]=len(out)-result["working_representatives"]
    result["without_even_conditional_candidate"]=sum(not r.get("working_representative") and not r.get("conditional_representative") for r in out)
    frontier=current_competition_report(w,out,reviewed,basefreq,rankcaps,base)
    frontmap={x['model']:x for x in frontier}
    out=[{**m,'current_observed_frontier':frontmap[m['model']]} for m in out]
    result['current_frontier_status_counts']=dict(Counter(x['status'] for x in frontier))
    result['current_frontier_archive_comparisons']=sum(x['archive_comparisons'] for x in frontier)
    result['current_frontier_archive_strictly_bounded']=sum(x['archive_strictly_bounded'] for x in frontier)
    result['current_frontier_outside_compared']=sum(x['outside_compared'] for x in frontier)
    result['current_frontier_raw_catalog_replayed']=base is not None
    return result,out,outgroups



CAP_PACKET="stage643-development-spelling-caps-20261204.json"

def development_caps(w,base=None):
    """Locked exact spelling ceilings, not allocated lexical frequencies."""
    import base64,struct
    p=obj(w,CAP_PACKET)
    if (p["schema"]!="stage643-development-spelling-caps/1"
        or p["base_sha256"]!=obj(w,PACKET)["base_sha256"]
        or p["allocation"]!="spelling_upper_F_only"
        or p["production_changed"] or p["global_representative_certified"]
        or p["raw_sha256"]!="0739948f87084e1e8d402125f4eba303794ff8ef5b3f57f1d3bbf9f9148c1abb"):
        raise ValueError("development cap packet lock")
    raw=gzip.decompress(base64.b64decode("".join(p["gzip_base64_chunks"]),validate=True))
    if sha256(raw).hexdigest()!=p["raw_sha256"] or len(raw)!=8*p["slots"] or p["slots"]!=13241:
        raise ValueError("development cap bytes changed")
    values=struct.unpack("<"+"d"*p["slots"],raw)
    if values[0]!=-1 or not all(v==-1 or 0<=v<=100 for v in values):
        raise ValueError("invalid ceiling")
    result={f"et11:membership:{i}":v for i,v in enumerate(values) if v>=0}
    if len(result)!=p["count"] or len(result)!=7651:raise ValueError("development scope loss")
    if base is not None:
        if digest(base)!=p["base_sha256"]:raise ValueError("base changed")
        with sqlite3.connect(base.resolve().as_uri()+"?mode=ro",uri=True) as db:
            actual={i:cap_from_base(json.loads(doc)) for i,doc in db.execute("""SELECT a.id,s.payload FROM archival_diagnostic a
                    JOIN spelling_frequency s ON a.language=s.language AND a.word=s.word
                    WHERE a.split='development' AND s.mode='exact'""")}
        if actual.keys()!=result.keys() or any(not math.isclose(actual[i],v,abs_tol=1e-10,rel_tol=1e-12) for i,v in result.items()):
            raise ValueError("original development caps differ")
    return result

def refine_documented_rank(w,models,reviewed,frequencies,caps):
    """Prove additional incumbents using the existing interval gate.

    Keep all old scopes. A spelling cap may eliminate a competitor but may
    not supply its positive lower lexical frequency or promote membership.
    """
    by=defaultdict(list)
    for i,q in reviewed.items():
        if q.get("documented_model") and q["authority"] in ALLOWED and q.get("role")!="base" and not q.get("owner_derivative_rank_exclusion"):
            by[q["documented_model"]].append((i,q))
    owner=obj(w,"membership-manual-decisions-20261203.json")
    out=[];added=0;incompatible=[]
    for m in models:
        k=m["model"]
        if m.get("working_representative"):out.append(m);continue
        candidates=by[k];ranks=[];lookup={};bad=False
        for i,q in candidates:
            F=frequencies.get(i,q.get("frequency_F"))
            cap=min(caps.get(i,100),q.get("spelling_upper_F",100))
            lo,hi=bounds(F) if F is not None else (0,100)
            if lo>cap+1e-10:
                incompatible.append(dict(model=k,scope=i,lower_F=lo,spelling_upper_F=cap))
                bad=True;break
            interval=[lo,max(lo,min(hi,cap))]
            ranks.append(dict(scope=i,lexeme=q["lexeme"],F=interval,model=k,confirmed_membership=True,
                              first_component_proven=True,exact_lexeme_frequency=F is not None,excluded=False))
            lookup[i]=(q,interval)
        holds=m.get("new_competitor_holds",[])
        if bad or any(i not in lookup for i in holds):out.append(m);continue
        proof=select(k,ranks,True)
        i=proof["representative_scope"]
        if i is None:out.append(m);continue
        q,F=lookup[i];family=m["family"].split(":")[-1]
        if any(x.get("family")==family and x["language"]==m["language"] and x.get("verdict")=="exclude" and q["word"] in x["words"] for x in owner):
            out.append(m);continue
        rep=dict(scope=i,lexeme=q["lexeme"],sense=q["sense"],word=q["word"],first_component=q["documented_first_component"],F=F)
        out.append({**m,"working_representative":rep,"conditional_representative":None,
                    "status":"selected_documented_subpool_pending_full_frontier",
                    "new_competitor_holds":[],"additional_rank_proof":"strict_dominance_with_development_spelling_caps"})
        added+=1
    return out,added,incompatible

def current_competition_report(w,models,reviewed,frequencies,caps,base=None):
    """Refresh all captured family/model comparisons using current proofs.

    No closure of an unobserved search universe is inferred. This is a
    prioritization ledger, not a normative selection or membership decision.
    """
    from select_stage643_observed_representatives import NAME, SAFE, verify
    verify(w)
    packet=obj(w,NAME);pins=packet["source_digests"]
    ranks={x["model"]:x for x in read(w,"cross-source-model-frontier-ranking",pins["rank"])}
    pri={x["model"]:x for x in read(w,"model-frequency-frontier-priorities",pins["priorities"])}
    if ranks.keys()!=pri.keys():raise ValueError("frontier model mismatch")
    family_priors=defaultdict(list);byfamily=defaultdict(list)
    for x in pri.values():family_priors[x["family"],x["language"]].append(x)
    for i,q in reviewed.items():byfamily[q["family"],q["language"]].append((i,q))
    rawcaps=development_caps(w,base)
    newer=obj(w,"stage643-parallel-recovery-checkpoint-20261203.json")["conditional_comparisons"]
    links=obj(w,"membership-documentary-links-20261203.json")
    binding=obj(w,"native-membership-binding-resolution-20261203.json")["records"]
    owner=obj(w,"membership-manual-decisions-20261203.json")
    v,b=packet["newer_scope_controls"]
    bound_reasons={"ceiling_strictly_below_verified_frequency_floor","reconciled_POS_ceiling_strictly_below_verified_frequency_floor"}
    structural=SAFE-bound_reasons-{"proven_other_first_model"}
    records=[]
    for m in models:
        k=m["model"];f=m["family"];lang=m["language"];rep=m.get("working_representative")
        result=dict(model=k,family=f,language=lang,incumbent=rep,
            archive_comparisons=0,archive_strictly_bounded=0,archive_open=[],
            outside_compared=0,outside_open=[],newer_open=[],status="no_current_incumbent",
            global_inventory_certified=False,final_representative=None)
        if not rep:records.append(result);continue
        floor=bounds(rep["F"])[0]
        if floor<=0:raise ValueError("nonpositive incumbent")
        old=pri.get(k);source=old or next(iter(family_priors[f,lang]),None);r=ranks.get(k)
        if source is None:
            result["status"]="archive_frontier_not_captured";records.append(result);continue
        seen=set()
        def compare(i,word,why):
            if i==rep["scope"]:return
            result["archive_comparisons"]+=1
            q=reviewed.get(i)
            if q and (q["family"],q["language"],q["word"])!=(f,lang,word):
                raise ValueError("current competitor identity drift")
            if why in structural:return
            if q and (q.get("owner_derivative_rank_exclusion") or q.get("role")=="base" or q["authority"] in {"owner_excluded","prior_owner_excluded_or_transferred"}):return
            if q and q.get("documented_model") and q["documented_model"]!=k and q["authority"] in ALLOWED:return
            if old and why=="proven_other_first_model" and (not q or q.get("documented_model")!=k):return
            interval=frequencies.get(i,q.get("frequency_F") if q else None)
            hi=min(bounds(interval)[1] if interval else 100,caps.get(i,q.get("spelling_upper_F",100) if q else 100),rawcaps.get(i,100))
            if hi<floor or (old and why in bound_reasons and floor>=old["verified_positive_F_floor"]):
                result["archive_strictly_bounded"]+=1;return
            result["archive_open"].append(dict(scope=i,word=word,previous_reason=why,upper_F=hi))
        for why,values in source["frontier_candidates_by_reason"].items():
            for i,word in values:
                if i in seen:raise ValueError("duplicate archived competitor")
                seen.add(i);compare(i,word,why)
        if len(seen)!=source["archived_family_language_count"]:raise ValueError("archive competitor loss")
        for i,q in byfamily[f,lang]:
            if i not in seen:compare(i,q["word"],"current_extra_scope")
        if r:
            for c in r["observed_outside_candidates"]:
                result["outside_compared"]+=1
                if c["documented_separate_model"] and c["documented_separate_model"]!=k:continue
                if c["every_observed_reading_is_excluded_from_this_model_only"] or c["every_observed_reading_is_grammatical_or_owner_excluded"]:continue
                hi=bounds(c["exact_source_consolidated_F"])[1] if c["exact_source_consolidated_F"] is not None else bounds([0,c["highest_observed_ceiling"]])[1]
                if hi>=floor:result["outside_open"].append(dict(word=c.get("word",c.get("key")),upper_F=hi))
            for spelling in r["untriaged_potentially_competitive_outside_spellings"]:
                result["outside_open"].append(dict(untriaged=spelling,upper_F=100))
        family=f.split(":")[-1];comparisons=[x for x in newer if x["model"]==k]
        def controlled(x):
            return x["spelling_upper_F"]<floor or (x["incumbent_spelling"] and x["word"]==rep["word"]) or (k==v["model"] and x["word"]==v["word"])
        for x in comparisons:
            if not controlled(x):result["newer_open"].append(dict(word=x["word"],reason="newer_spelling",upper_F=x["spelling_upper_F"]))
        for x in links:
            if (x["family"],x["language"])!=(family,lang) or x["documentary_verdict"]!="support":continue
            if k==v["model"] and x["word"]==v["word"] and x["reading"] in v["readings"]:continue
            if any(y["word"]==x["word"] and controlled(y) for y in comparisons):continue
            result["newer_open"].append(dict(word=x["word"],reason="newer_documentary_support"))
        for x in binding:
            if (x["family"],x["language"])!=(f,lang):continue
            if k==b["model"] and x["word"]==b["word"] and x["normalized_form"]==b["normalized_form"]:continue
            result["newer_open"].append(dict(word=x["word"],reason="newer_lexical_binding"))
        for x in owner:
            if (x.get("family"),x["language"])==(family,lang) and (rep["word"] in x["words"] or x.get("verdict")!="exclude"):
                result["newer_open"].append(dict(words=x["words"],reason="newer_owner_review"))
        if result["archive_open"]:result["status"]="archive_competition_open"
        elif not r or not r["observed_outside_candidates"]:result["status"]="outside_frontier_not_captured"
        elif result["outside_open"]:result["status"]="outside_competition_open"
        elif result["newer_open"]:result["status"]="newer_intake_competition_open"
        else:result["status"]="strict_dominance_within_captured_frontier"
        records.append(result)
    if len(records)!=len(models) or len({x["model"] for x in records})!=len(models):raise ValueError("current frontier census mismatch")
    return records

def materialize(w,out,base=None,frequency_zip=None,dictionary_zip=None,historical_zip=None,german_original=None,eight_overlay=None,eight_frequency=None,eight_en_es_it=None,eight_en_it_frequency=None,reviewed_model_packets=None,reviewed_frequency_packets=None,archived_frequency_packet=None):
    stats,models,groups=derive(w,base,frequency_zip,dictionary_zip,historical_zip,german_original,eight_overlay,eight_frequency,eight_en_es_it,eight_en_it_frequency,reviewed_model_packets,reviewed_frequency_packets,archived_frequency_packet);out.mkdir(parents=True,exist_ok=True)
    for name,rows in (("working-model-registry",models),("archived-group-blockers",groups)):
        data="".join(json.dumps(q,ensure_ascii=False,sort_keys=True,separators=(",",":"))+"\n" for q in rows).encode()
        target=out/(name+".jsonl.gz");tmp=target.with_suffix(".partial");tmp.write_bytes(gzip.compress(data,mtime=0));tmp.replace(target)
        stats[name+"_sha256"]=sha256(data).hexdigest()
    target=out/"receipt.json";tmp=target.with_suffix(".partial");tmp.write_text(json.dumps(stats,sort_keys=True,indent=2)+"\n");tmp.replace(target)
    return stats
if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--base",type=Path);parser.add_argument("--frequency-zip",type=Path);parser.add_argument("--dictionary-zip",type=Path);parser.add_argument("--historical-zip",type=Path);parser.add_argument("--german-original",type=Path);parser.add_argument("--out",type=Path);parser.add_argument("--eight-overlay",type=Path);parser.add_argument("--eight-frequency",type=Path);parser.add_argument("--eight-en-es-it",type=Path);parser.add_argument("--eight-en-it-frequency",type=Path);parser.add_argument("--reviewed-model-packet",type=Path,action="append");parser.add_argument("--reviewed-frequency-packet",type=Path,action="append")
    parser.add_argument("--archived-frequency-packet",type=Path)
    a=parser.parse_args();w=Path(__file__).parent
    print(json.dumps(materialize(w,a.out,a.base,a.frequency_zip,a.dictionary_zip,a.historical_zip,a.german_original,a.eight_overlay,a.eight_frequency,a.eight_en_es_it,a.eight_en_it_frequency,a.reviewed_model_packet,a.reviewed_frequency_packet,a.archived_frequency_packet) if a.out else derive(w,a.base,a.frequency_zip,a.dictionary_zip,a.historical_zip,a.german_original,a.eight_overlay,a.eight_frequency,a.eight_en_es_it,a.eight_en_it_frequency,a.reviewed_model_packet,a.reviewed_frequency_packet,a.archived_frequency_packet)[0],sort_keys=True))
