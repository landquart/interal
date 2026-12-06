"""Install only verified token-subset lower bounds for the given itWaC lexical identity."""
from argparse import ArgumentParser
from collections import defaultdict
from decimal import Decimal, ROUND_DOWN
from pathlib import Path
import gzip
import json
import os
import sqlite3
import tempfile

from automatic_frequency import canon, digest, intersect, recalc, dbread

DEN = Decimal(1559249022)
ROUND = Decimal(".000001")
SRC = "it/sorted.it.lemma.unigrams.cleaned_recommended_min100_ipm6.json"
PUB = "aa1dc78b2bcf1eb34c47c34a47c315933b2ea914e4059281321efdfb531493a1"

def apply(args):
    if digest(args.delta) != args.delta_sha or digest(args.control) != args.control_sha:
        raise ValueError("reviewed packet or original corpus context proof changed")
    with gzip.open(args.delta, "rt") as fp:
        package = list(map(json.loads, fp))
    control = json.loads(args.control.read_text())
    if not (isinstance(control,list) and len(package)==2 and {r["lemma"] for r in package}=={"locazione","settore"}):
        raise ValueError("unapproved tagged context packet")
    if (digest(args.control)!="a4ef7dbd837fe30ff41897bc02a283d62e2ba8cb9969f1271d3cd10184d9bdb3"
        or digest(args.extra_control)!="38f1f5894a18ced0a540f49c6c68f2cb4fc26e427ee4d776ad3ac1b8f85edc75"):
        raise ValueError("reviewed and exact zero-uppercase context required")
    d={q["title"]:q for q in control}
    extra=json.loads(args.extra_control.read_text())
    q,=[x for x in extra if x["spec"]==["locazione", False]]
    assert q["finished"] and q["exact_identity_match"] and q["count"]==q["pinned_exact_lower_raw"]==36465
    d["locazione:casecontrol_lower"]=dict(title="locazione:casecontrol_lower",actual=q["count"],finished=True,request_URL=q["request_URL"],
        response_sha256=q["response_sha256"],exact_identity_match=True,target=q["count"])
    names={"locazione","settore"}
    controls={f"{word}:{kind}":d[f"{word}:casecontrol_{kind}"] for word in names for kind in ("lower","upper")}
    from urllib.parse import parse_qs,urlsplit
    for word,count in (("locazione",36465),("settore",704093)):
        for mode,txt,n in (("lower",word,count),("upper",word.capitalize(),0)):
            v=controls[f"{word}:{mode}"]
            u=urlsplit(v["request_URL"]); a=parse_qs(u.query)
            assert u.netloc=="bellatrix.sslmit.unibo.it" and a.get("corpname")==["itwac_full"] and a.get("asyn")==["0"]
            assert a.get("q")==[f'q[lemma="{txt}"]'] and v["finished"] and v["actual"]==n
            controls[f"{word}:{mode}"]=dict(v, exact_identity_match=True, target=n)
    contexts={f"{word}:context":d[f"{word}:ctx"] for word in names}
    if not all(x["finished"] and x["exact_identity_match"] and x["actual"]==x["target"] for x in controls.values()):
        raise ValueError("corpus original count controls not finished")
    old=dbread(args.index)
    sources={x:json.loads(p)["lock"] for x,p in old.execute("select id,payload from ipm_source where language='it'")}
    assert sources[SRC]["sha256"] == PUB
    seen={}
    for r in package:
        i,w=r["lexeme"],r["lemma"]
        if (i in seen or r["language"]!="it" or r["source"]!=SRC or r["public_controls_sha256"]!=args.control_sha
            or r["normalization_denominator"]!=int(DEN) or r["sense_IPM_certified"]
            or r["lexical_IPM_point_certified"] or not r["no_canonical_changes"]
            or not r["dubious_or_proper_tokens_not_allocated"] or not r["corpus_pos_subset_verified"]):
            raise ValueError("non-exact or overclaimed interval packet")
        if (r["source_sha256"]!=PUB or r["raw_archive_sha256"]!="3a4e5e52a61898b340edf7d7e16ed46db60ec2ad2ecd288a274b2a43f67ec4bd"
           or r["raw_member_sha256"]!="a4e00668355a26380f98b8c5ad12f94ebcbd773e2a6ae6e4e0135a49aacfe138"
           or r["body_and_corpus_info"]["frozen_unigram_total_tokens"]!=1909826324
           or r["body_and_corpus_info"]["public_tagged_token_count"]!=1909826323
           or r["body_and_corpus_info"]["same_total_unique_lemma_rows"]!=4724603):
            raise ValueError("original corpus and approved strata are not shared by the concordancer")
        if old.execute("select id from ipm_lexeme where language='it' and lower(word)=lower(?) order by id",(w,)).fetchall()!=[(i,)]:
            raise ValueError("overlapping casefolded lexical identities prevent positive transfer")
        witnesses=old.execute("select m.id,m.sense_id,m.family,z.model_id from binding z join membership m on m.id=z.membership_id where m.lexeme_id=? order by m.id",(i,)).fetchall()
        expected=sorted((x["scope"],x["sense"],x["family"],x["model"]) for x in r["unchanged_bindings"])
        if not witnesses or witnesses!=expected or any(old.execute("select 1 from residual where protected=1 and id=?",(x[0],)).fetchone() for x in witnesses):
            raise ValueError("active membership scope or protection mismatch")
        if old.execute("select 1 from owner_model_resolution m join membership s on s.id=m.scope where s.lexeme_id=?",(i,)).fetchone():
            raise ValueError("protected owner adjudication review exists")
        observation=r["context_query_snapshot"]
        expected_controls=[controls[w+":lower"],controls[w+":upper"]]
        if (not observation["finished"] or observation["actual"]!=r["corpus_tagged_context_count"]
            or observation!=contexts[w+":context"] or sorted(expected_controls,key=lambda x:x["title"])!=sorted(r["both_case_accounting_controls"],key=lambda x:x["title"])
            or not r["publisher_lexical_identity_bridge"]["rationale"]
            or not all(x["exact_noun"] for x in r["frozen_recipient_noun_loci"])):
            raise ValueError("explicit exact lexical identity or token POS proof mismatch")
        from urllib.parse import parse_qs,urlsplit
        loc=urlsplit(observation["request_URL"])
        params=parse_qs(loc.query)
        if loc.netloc!="bellatrix.sslmit.unibo.it" or params.get("corpname")!=["itwac_full"] or params.get("asyn")!=["0"]:
            raise ValueError("concordancer request is not an exact completed original-corpus query")
        cql=params["q"][0]
        if f'word="{w}"' not in cql or f'lemma="{w}"' not in cql or 'tag="NOUN"' not in cql:
            raise ValueError("count does not identify original orthography, lemma and noun POS")
        required={"settore":("et11:lexeme:10439",'q[word="settore" & lemma="settore" & tag="NOUN"][word="circolare" & tag="ADJ"]',35),
                  "locazione":("et11:lexeme:6172",'q[word="contratto"][word="di"][word="locazione" & lemma="locazione" & tag="NOUN"]',3468)}
        ident, exact_q, count=required[w]
        raw=r["original_raw_case_loci"]
        if ((i,cql,observation["actual"])!=(ident,exact_q,count)
            or len(raw)!=1 or raw[0][0]<1 or raw[0][1:]!=[w,expected_controls[0]["actual"]]
            or expected_controls[1]["actual"]!=0 or r["extra_lower_control_receipt_sha256"]!=digest(args.extra_control)):
            raise ValueError("original positive lowercase count and zero uppercase, with exact finite context, are required")
        lo,hi=r["proposed_IPM_interval"]
        floor=(Decimal(observation["actual"])*1000000/DEN).quantize(ROUND,rounding=ROUND_DOWN)
        if not 0<lo<hi or Decimal(str(lo))!=floor or observation["actual"]>expected_controls[0]["actual"]:
            raise ValueError("lower scoped count cannot certify the interval")
        frozen=old.execute("select observed_ipm from ipm_spelling where source_id=? and language='it' and word=?",(SRC,w)).fetchone()
        if not frozen or frozen[0]!=hi:
            raise ValueError("upper bound must keep the original approved aggregate")
        seen[i]=r
    if args.out.exists():
        raise FileExistsError(args.out)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    stats=defaultdict(int); changes=[]
    with tempfile.TemporaryDirectory(dir=args.out.parent,prefix=".it-context-proof-") as work:
        scratch=Path(work)/"index.sqlite"
        c=sqlite3.connect(scratch)
        old.backup(c)
        c.execute('pragma foreign_keys=on')
        with c:
            for i,r in sorted(seen.items()):
                lo,hi,p=c.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone()
                v=json.loads(p)
                if v['conflicts']:
                    raise ValueError("unresolved earlier frequency conflict")
                already={a.get('evidence_id'):a for a in v['source_evidence'] if a.get('evidence_id')}
                eid=r['evidence_id']
                if eid in already:
                    if already[eid]!=r:
                        raise ValueError("source evidence changed under same identifier")
                    stats['already_applied']+=1
                    continue
                z=intersect(v['IPM'][SRC],r['proposed_IPM_interval'])
                if v['IPM'][SRC]!=r["source_bound_previous"] or z is None or z[0] <= v['IPM'][SRC][0]:
                    raise ValueError("proof must raise the exact lexical lower bound without contradiction")
                v['IPM'][SRC]=z
                v['source_evidence'].append(r)
                oldp, point=c.execute('select evidence,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,SRC)).fetchone()
                meta=json.loads(oldp)
                if point is not None or meta["sense_IPM_certified"]:
                    raise ValueError("existing exact point or sense observation is not replaceable")
                meta["proofs"].append(r)
                c.execute("""update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state='verified_exact_contextual_lexical_floor',evidence=?
                             where lexeme_id=? and source_id=?""",(*z,canon(meta),i,SRC))
                was=v["typed_frequency"]
                v["source_F"],v["categories"]=recalc(sources,v["IPM"])
                v["F"]=v["source_F"]
                for _, lim in v["legacy_F_constraints"]:
                    v["F"]=intersect(v["F"],lim)
                    if v["F"] is None:
                        raise ValueError("current same-lexeme floor and preserved bounds are incompatible")
                v["typed_frequency"]=True
                assert v['F'][0]>=lo-1e-10 and v['F'][1]<=hi+1e-10
                c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*v['F'],canon(v),i))
                c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id in (select id from membership where lexeme_id=?)',(*v['F'],i))
                stats['lexemes']+=1
                stats['newly_typed_lexemes']+=not was
                stats['new_contextual_lower_bounds']+=1
                changes.append({"lexeme":i,"word":r["lemma"],"before_F":[lo,hi],"after_F":v["F"],"source_IPM":z})
        assert c.execute('pragma integrity_check').fetchall()==[('ok',)]
        assert not c.execute('pragma foreign_key_check').fetchall()
        for table in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source'):
            q='select * from '+table+' order by 1,2'
            assert c.execute(q).fetchall()==old.execute(q).fetchall(),table
        assert c.execute('select membership_id,model_id from binding order by 1,2').fetchall()==old.execute('select membership_id,model_id from binding order by 1,2').fetchall()
        c.close();old.close();os.replace(scratch,args.out)
    report={"schema":"stage643-itwac-contextual-floors/1","input_index_sha256":digest(args.index),
            "delta_sha256":args.delta_sha,"control_sha256":args.control_sha,"output_sha256":digest(args.out),
            "new_positive_points":0,"membership_changes":0,"model_binding_changes":0,"protected_changes":0,
            "counts":dict(stats),"lexeme_changes":changes}
    args.out.with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
    print(json.dumps(report["counts"],sort_keys=True))

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for a in ("index","delta","control","out"):p.add_argument("--"+a,type=Path,required=True)
    for a in ("delta-sha","control-sha"):p.add_argument("--"+a,required=True)
    p.add_argument("--extra-control",required=True,type=Path)
    apply(p.parse_args())
