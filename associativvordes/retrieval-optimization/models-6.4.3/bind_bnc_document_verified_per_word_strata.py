"""Recover lexical floors from independently linked document × exact contributor counts."""
from argparse import ArgumentParser
from collections import Counter,defaultdict
from decimal import Decimal,ROUND_DOWN
from hashlib import sha256
from html import unescape
from pathlib import Path
from zipfile import ZipFile
import gzip,json,lzma,re

from inventory_model_frequency_scopes import BASE_LOCK,digest,dump,sql
from verified_frequency_packet import verify
from verify_english_gcide_first_models import load
from audit_original_bnc_transformation import DEN,SID,PIN as RAW_PIN
from read_public_bnc_xml_tagged_profiles import PIN as XML_PIN,ATTR
from replay_bnc_original_document_distributions import DOC_PIN
from bind_additional_BNC_named_lexical_document_floors import GRM,NATIVE_PIN,normalize_gloss
from replay_bnc_spacy_lookups import round_ipm
from review_frequency_model_frontier import recalc

def run(w,base,repo,raw,old,xml,wheel,native,participle=False,strict_prefix=False,serial_source=False,member=None,unresolved_frontier=False,supplement_disjoint=False,numbered_source=False,multilingual_numbered=False,contact_history=False,scrib_history=False,cross_pivots=False,natio_inter=False,struct_history=False,documentary_packet=None):
    if (digest(base),digest(raw),digest(old),digest(xml),digest(native))!=(BASE_LOCK,RAW_PIN,DOC_PIN,XML_PIN,NATIVE_PIN):
        raise ValueError("exact original count source or independent publisher changed")
    expected={}
    for label in ("english-gcide-attested-first-models","english-gcide-supplementary-first-models","bnc-frozen-English-frequency-frontier-50"):
        for x in load(w,label,"output_sha256"):
            a=x|{"exact_lexical_gloss":x.get("exact_frozen_reading",x.get("exact_lexical_gloss"))}
            k=a["word"]
            if k in expected and any(expected[k][z]!=a[z] for z in ("archive_id","pos","lexeme","sense")):raise ValueError("multiple exact head scope")
            expected[k]=a
    compounds=load(w,"english-shared-latin-candidate-bridge-review","output_sha256")
    rights={a["archive_id"]:a for a in load(w,"english-shared-latin-verified-bridges","output_sha256")}
    with sql(base) as d:
        for q in compounds:
            r=rights.get(q["scope"])
            if not r:continue
            z,=d.execute("SELECT payload FROM archival_diagnostic WHERE id=?",(q["scope"],)).fetchone()
            expected[q["word"]]=r|{"pos":{"noun":"N","verb":"V","adj":"ADJ","adv":"ADV"}[q["archival_POS"]],
                                  "exact_lexical_gloss":json.loads(z)["gloss"]}
    if participle or strict_prefix:
        expected={}
        qfile=w/"classical-exact-model-route-evidence.jsonl.gz"
        qraw=gzip.decompress(qfile.read_bytes())
        if sha256(qraw).hexdigest()!=json.loads((w/"classical-model-route-receipt.json").read_text())["exact_route_sha256"]:
            raise ValueError("exact lexical role source changed")
        archive={z["archive_id"]:z for z in map(json.loads,qraw.splitlines())}
        with sql(base) as d:
            for a in load(w,"known-classical-prefix-direct-archived-scopes" if strict_prefix else "exact-classical-participle-parent-bridges","output_sha256"):
                if a["language"]!="en":continue
                i=a["archive_id"];r=archive[i]
                row,=d.execute("SELECT payload FROM archival_diagnostic WHERE id=?",(i,)).fetchone()
                if a["word"] in expected:raise ValueError("colliding lexical scope")
                p={"noun":"N","verb":"V","adj":"ADJ","adv":"ADV"}[r["archived_pos"]]
                expected[a["word"]]=a|{"pos":p,"exact_lexical_gloss":json.loads(row)["gloss"]}
    if serial_source:
        from inventory_model_frequency_scopes import MEMBER_LOCK
        if member is None or digest(member)!=MEMBER_LOCK:raise ValueError("wrong archival lexical POS overlay")
        expected={}
        t=load(w,"independently-reviewed-source-role-model-deltas","output_sha256")
        with sql(base) as d,sql(member) as m:
            for a in t:
                if a["language"]!="en":continue
                i=a["archive_id"]
                if a["word"] in expected:raise ValueError("ambiguous new same-word serial lexical sense")
                pos,st=m.execute("SELECT pos,archive_status FROM archive_evidence WHERE id=?",(i.rsplit(":",1)[-1],)).fetchone()
                if st!="confirmed":raise ValueError("archived lexical scope not confirmed")
                row,=d.execute("SELECT payload FROM archival_diagnostic WHERE id=?",(i,)).fetchone()
                p={"noun":"N","verb":"V","adj":"ADJ","adv":"ADV"}[pos]
                expected[a["word"]]=a|{"pos":p,"exact_lexical_gloss":json.loads(row)["gloss"]}
    if unresolved_frontier:
        from inventory_model_frequency_scopes import MEMBER_LOCK
        if member is None or digest(member)!=MEMBER_LOCK:
            raise ValueError("wrong archival lexical POS overlay")
        needed={i for q in load(w,"earlier-frequency-blocker-snapshot62","output_sha256") if q["first_actual_blocker"]=="original_lexeme_frequency_unresolved" and q["language"]=="en" for i in q["scopes_awaiting_typed_frequency_proof"]}
        all_cases=load(w,"earlier-frequency-blocker-English-verified-bindings62","output_sha256")
        by_head=defaultdict(list);expected={}
        with sql(member) as m:
            for a in all_cases:
                i=a["scope"]
                if i not in needed:continue
                pos,st=m.execute("SELECT pos,archive_status FROM archive_evidence WHERE id=?",(i.rsplit(":",1)[-1],)).fetchone()
                if st!="confirmed" or a["language"]!="en" or not a["documented_model"] or a["frequency_F"] is not None:
                    raise ValueError("scope is not an exactly documented earlier English frequency blocker")
                p={"noun":"N","verb":"V","adj":"ADJ","adv":"ADV"}.get(pos)
                if p is None:continue
                by_head[a["word"]].append(dict(archive_id=i,word=a["word"],pos=p,lexeme=a["lexeme"],sense=a["sense"],
                    exact_lexical_gloss=a["gloss"],stable_model=a["documented_model"],first_component=a["documented_first_component"],
                    family=a["family"],reference=a["evidence_locators"]))
        if {i for cases in by_head.values() for a in cases for i in [a["archive_id"]]}!=needed:
            raise ValueError("missing part of the targeted English replay baseline")
        expected={k:v[0] for k,v in by_head.items() if len(v)==1}
    if numbered_source or multilingual_numbered or contact_history or scrib_history or cross_pivots or natio_inter or struct_history or documentary_packet:
        expected={}
        label="cross-recipient-pinned-latent-classical-pivots" if cross_pivots else ("scrib-explicit-prefix-recipient-histories" if scrib_history else ("contactus-contagio-shared-first-history" if contact_history else ("multilingual-shared-numbered-ancestor-histories" if multilingual_numbered else "classical-numbered-ancestor-roles")))
        if natio_inter:label="natio-and-inter-exact-scope-models"
        if struct_history:label="structura-independent-historical-branch-scopes"
        if documentary_packet:label=verify(w,documentary_packet)
        with sql(base) as d:
            for a in load(w,label,"output_sha256"):
                if a["language"]!="en":continue
                i=a["archive_id"]
                row,=d.execute("SELECT payload FROM archival_diagnostic WHERE id=?",(i,)).fetchone()
                pos={"noun":"N","verb":"V","adj":"ADJ","adv":"ADV"}[a["exact_archive_POS"]]
                if a["word"] in expected:raise ValueError("ambiguous exact scope for historical audit")
                expected[a["word"]]=a|{"pos":pos,"exact_lexical_gloss":json.loads(row)["gloss"]}
    with ZipFile(wheel) as z:table=z.read("spacy_lookups_data/data/en_lemma_lookup.json.gz")
    if sha256(table).hexdigest()!="8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05":
        raise ValueError("approved historical transform changed")
    lemma=json.loads(gzip.decompress(table));forms=defaultdict(Counter)
    for b in raw.open(encoding="utf8"):
        a,n,*_=b.strip().split("\t");k=lemma.get(a,a)
        if k in expected:forms[k][a]+=int(n)
    cfg={q["id"]:q for q in json.loads((repo/"frequency-stage-4.7/source-lock.json").read_text())["sources"]}
    q=repo/"frequency lists"/SID
    if digest(q)!=cfg[SID]["sha256"]:raise ValueError("approved BNC source bytes changed")
    val={k:Decimal(a) for x in json.loads(q.read_text(),parse_float=Decimal).values() for k,a in x.items() if k in expected}
    valid={k for k in expected if forms[k] and val.get(k)==round_ipm(sum(forms[k].values()))}
    words={w for k in valid for w in forms[k]}
    known={a["legacy_length_not_identity"]:a["document"] for a in load(w,"bnc-exact-independent-document-control-links","output_sha256")
           if sum(map(len,a["matched_controls"]))==sum(map(len,a["controls_both_sources_nonzero_or_present"]))}
    originally_full_control_count=len(known)
    if supplement_disjoint:
        f="bnc-second-disjoint-document-links"
        r=json.loads((w/(f+"-receipt.json")).read_text())
        keys=set(r["new_disjoint_control_words"])
        if len(r["new_disjoint_control_words"])!=len(keys) or keys & words:
            raise ValueError("new independent controls overlap a particular target's original wordform set")
        from replay_bnc_document_control_links import ALL
        if set(ALL) & words:raise ValueError("earlier controls overlap a particular target's original wordform set")
        for q in load(w,f,"output_sha256"):
            n=q["legacy_proxy"];p=q["document"]
            if n in known or p in known.values() or q["new_disjoint_controls_agree"]<20 or q["max_nonmatching_legacy_count"]>q["new_disjoint_controls_agree"]-10:
                raise ValueError("the disjoint independent document join is not unique")
            known[n]=p
    raw_docs=defaultdict(dict);targets={k.encode():k for k in words}
    with lzma.open(old,"rb") as f:
        for n,b in enumerate(f,1):
            a,num,d=b.split()
            if a not in targets:continue
            nd=int(d)
            if nd not in known:continue
            prev=raw_docs[nd].setdefault(targets[a],[])
            prev.append([n,int(num)])
    regex=re.compile(rb'<w\b[^>]*>\s*(?P<w>'+b"|".join(sorted(re.escape(x) for x in targets))+rb')\s*</w>',re.I)
    source_loci=defaultdict(list);counts=Counter()
    with ZipFile(xml) as z:
        for n,d in known.items():
            doc=z.read(d);literal=Counter();typed=defaultdict(Counter)
            for m in regex.finditer(doc):
                w0=m["w"].decode().lower();literal[w0]+=1
                attrs={k.decode():v.decode() for k,v in ATTR.findall(m[0].split(b">",1)[0])}
                if attrs.get("c5")=="NP0":continue
                head=attrs.get("hw","").casefold()
                if head in valid and w0 in forms[head] and attrs.get("pos")==GRM[expected[head]["pos"]][1]:
                    typed[head][w0]+=1
            for k,q in typed.items():
                for w0,t in q.items():
                    o=raw_docs[n].get(w0,[])
                    if len(o)==1 and o[0][1]==literal[w0] and t<=literal[w0]:
                        counts[k]+=t
                        source_loci[k].append([d,w0,o[0][0],literal[w0],t])
    kset=set(counts)
    pf=re.compile(rb'"word"\s*:\s*"(?:'+b"|".join(sorted(re.escape(x.encode()) for x in kset))+rb')"')
    lex=defaultdict(list)
    with gzip.open(native,"rb") as g:
        for n,b in enumerate(g,1):
            if not pf.search(b):continue
            a=json.loads(b);k=a.get("word")
            if k not in kset or a.get("lang_code")!="en" or a.get("pos")!=GRM[expected[k]["pos"]][0]:continue
            sens=[s for s in a.get("senses",[]) if s.get("glosses") and not s.get("form_of") and not s.get("alt_of")]
            if not sens:continue
            g={normalize_gloss(y) for s in sens for y in [*s.get("glosses",()),*s.get("raw_glosses",())]}
            lex[k].append((n,sha256(b).hexdigest(),bool(normalize_gloss(expected[k]["exact_lexical_gloss"] or "") in g)))
    if n!=1499161:raise ValueError("current lexical sense corpus not complete")
    result=[];state=Counter()
    with sql(base) as d:
        for k,u in sorted(expected.items()):
            if k not in valid:state["approved_exact_wordform_aggregate_not_reproduced"]+=1;continue
            if k not in counts:state["no_positive_labeled_token_in_exact_per_document_contributor"]+=1;continue
            m=lex[k]
            if len(m)!=1 or not m[0][2]:state["missing_or_competing_current_dictionary_pos_and_reading"]+=1;continue
            total=counts[k];measure=sum(forms[k].values())
            per_form=Counter()
            for d0,w0,line,all0,typed0 in source_loci[k]:per_form[w0]+=typed0
            if not 0<total<=measure or any(n>forms[k][w0] for w0,n in per_form.items()):
                raise ValueError("positive subset exceeds exact locked historical aggregate or constituent spelling")
            lo=float((Decimal(total)*1_000_000/DEN).quantize(Decimal(".000001"),rounding=ROUND_DOWN))
            b,=d.execute("SELECT payload FROM spelling_frequency WHERE language='en' AND word=? AND mode='exact'",(k,)).fetchone()
            obs=[]
            for a in json.loads(b)["observations"]:
                sid=a["source"]
                hi=None if any(r["match"]!="exact" for r in a["hits"]) else a["upper_IPM"]
                if sid==SID and [Decimal(str(r["ipm"])) for r in a["hits"] if r["match"]=="exact" and r["spelling"]==k]!=[val[k]]:
                    raise ValueError("reconciled count not part of approved lexical head source")
                obs.append(dict(source=sid,ipm=[lo if sid==SID else 0,hi]))
            sc,weighted=recalc(obs,cfg)
            result.append(dict(scope=u["archive_id"],family=u["family"],language="en",word=k,lexeme=u["lexeme"],sense=u["sense"],
                first_component=u["first_component"],model=u["stable_model"],F=sc,weighted_ipm=weighted,ipm_by_source=obs,
                reference=["https://hdl.handle.net/20.500.14106/2554",u["reference"][0]],
                number_of_labeled_words_safe_lower=total,matched_document_and_raw_wordform_loci=source_loci[k],
                unique_current_lexical_PoS_and_archive_gloss=m[0],source_full_lexeme_or_sense_freq_not_asserted=True,
                no_frequency_fixed_for_omissions=True,model_pool_closed=False,production_changed=False))
    name="bnc-document-strict-prefix-supplement-lexical-floors" if strict_prefix else ("bnc-document-participial-supplement-lexical-floors" if participle else "bnc-document-wordform-reconciled-lexical-floors")
    if serial_source:name="bnc-document-reconciled-serial-source-lexical-floors"
    if unresolved_frontier:name="bnc-document-unresolved-English-frontier-floors"
    if numbered_source:name="bnc-document-numbered-classical-histories-lexical-floors"
    if multilingual_numbered:name="bnc-document-multilingual-shared-numbered-histories-lexical-floors"
    if contact_history:name="bnc-document-contact-lineage-lexical-floors"
    if scrib_history:name="bnc-document-scrib-explicit-prefix-lexical-floors"
    if cross_pivots:name="bnc-document-cross-recipient-pivots-lexical-floors"
    if natio_inter:name="bnc-document-natio-inter-lexical-floors"
    if struct_history:name="bnc-document-struct-branch-lexical-floors"
    if documentary_packet:name="bnc-document-"+documentary_packet+"-lexical-floors"
    if supplement_disjoint:
        name += "-plus-disjoint-witnesses"
    p=dict(anchored_documents_with_all_independent_controls_equal=originally_full_control_count,
           total_anchored_documents_with_exact_joins=len(known), supplementary_disjoint_document_joins_used=supplement_disjoint,
           joint_original_positive_POS_lower_bounds=len(result),
           attempted_unique_normalized_lexical_heads=len(expected),held_or_unavailable=dict(state),
           exact_lemma_POS_counts_do_not_distribute_individual_sense_frequency=True,production_changed=False,
           output_sha256=dump(w/(name+".jsonl.gz"),result))
    if not supplement_disjoint:
        p.pop("total_anchored_documents_with_exact_joins")
        p.pop("supplementary_disjoint_document_joins_used")
    (w/(name+"-receipt.json")).write_text(json.dumps(p,sort_keys=True,indent=2)+"\n")
    print(p,flush=True)
if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("work","base","repo","raw","old","xml","wheel","native"):p.add_argument("--"+n,type=Path,required=True)
    spec=p.add_mutually_exclusive_group()
    spec.add_argument("--participle",action="store_true")
    spec.add_argument("--strict-prefix",action="store_true")
    spec.add_argument("--serial-source",action="store_true")
    spec.add_argument("--unresolved-frontier",action="store_true")
    spec.add_argument("--numbered-source",action="store_true")
    spec.add_argument("--multilingual-numbered",action="store_true")
    spec.add_argument("--contact-history",action="store_true")
    spec.add_argument("--scrib-history",action="store_true")
    spec.add_argument("--cross-pivots",action="store_true")
    spec.add_argument("--natio-inter",action="store_true")
    spec.add_argument("--struct-history",action="store_true")
    spec.add_argument("--documentary-packet")
    p.add_argument("--member",type=Path)
    p.add_argument("--supplement-disjoint",action="store_true")
    a=p.parse_args();run(a.work,a.base,a.repo,a.raw,a.old,a.xml,a.wheel,a.native,a.participle,a.strict_prefix,a.serial_source,a.member,a.unresolved_frontier,a.supplement_disjoint,a.numbered_source,a.multilingual_numbered,a.contact_history,a.scrib_history,a.cross_pivots,a.natio_inter,a.struct_history,a.documentary_packet)
