"""Transactional BNC lexical intervals from an independently checked exact packet."""
import argparse, gzip, hashlib, json, os, sqlite3, tempfile
from decimal import Decimal as D, ROUND_DOWN, ROUND_HALF_UP
from pathlib import Path
from collections import Counter
from automatic_frequency import canon, digest, intersect, recalc, dbread

DEN=D(95796123); M=D(1000000); Q=D(".000001")
SRC="en/bnc-clean2.lemmatized_spacy_ipm6.json"
LOCK="2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f"
LABELS={'event': (1000, 5, 'SUBST'), 'obtain': (11761, 5, 'VERB'), 'pension': (8813, 3, 'SUBST'), 'subsequent': (10531, 1, 'ADJ'), 'suppose': (9144, 12, 'VERB')}
PINS={'approved': '2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
 'bnc-clean2.num': '5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
 'bnc-doc.num.xz': 'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
 'document_identity': '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0',
 'edition.zip': '5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
 'en_lookup.gz': '8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',
 'matched_bags': 'b462b93d597c59081ded60dd8a7c7e19b683b2234fd23acaa795b2b7a6d19c39'}
BASELINE='185d69932568baba02d7d309e8da0b41cda5cbab84337d8d367a40ae8ed56483'
PACK_REFERENCE='0f5e978693e3d4e02264b0645f70f0a5dc5f17c77ac60b57d9d994a68405c742'
REVIEWED = {
    'b213446803422b2f9843c443aa0b5e54a0744e02b83e68d7de0bdac009cd0e7f': (LABELS,PINS,BASELINE,PACK_REFERENCE),
    'ebb0e39c35425dc9314c20ad09668b8a7409a2011bd4bb00fb8b7446b20b4483': ({'allocation': (6129, 1, 'SUBST'),
  'alteration': (1715, 1, 'SUBST'),
  'context': (11990, 4, 'SUBST'),
  'dormant': (3869, 1, 'ADJ'),
  'error': (3931, 3, 'SUBST'),
  'grateful': (5187, 1, 'ADJ'),
  'interval': (343, 14, 'SUBST'),
  'manner': (17, 1, 'SUBST'),
  'promote': (740, 2, 'VERB'),
  'salad': (10123, 4, 'SUBST')},
 {'approved': '2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
  'bnc-clean2.num': '5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
  'bnc-doc.num.xz': 'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
  'document_identity': '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0',
  'edition.zip': '5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
  'en_lookup.gz': '8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',
  'matched_bags': 'b462b93d597c59081ded60dd8a7c7e19b683b2234fd23acaa795b2b7a6d19c39'},
 'c827c7efcccaeca749ecbe950286d675c8be111c59a6ae295c046a9b53d4a8a5',
 'c827c7efcccaeca749ecbe950286d675c8be111c59a6ae295c046a9b53d4a8a5'),
    '6aaadd445b012da31172675b9b7c795c1da03cd3ea1fa67c93bce17f91f0a804': ({'aspect': (10967, 4, 'SUBST'),
  'creation': (3078, 3, 'SUBST'),
  'crescendo': (3199, 4, 'SUBST'),
  'fact': (1114, 6, 'SUBST'),
  'incredible': (3143, 2, 'ADJ'),
  'luminary': (6715, 1, 'SUBST'),
  'modern': (7628, 2, 'ADJ'),
  'movement': (743, 1, 'SUBST'),
  'peaceful': (8546, 1, 'ADJ'),
  'portable': (9234, 1, 'ADJ'),
  'section': (10390, 1, 'SUBST'),
  'sector': (10391, 13, 'SUBST'),
  'solution': (10818, 1, 'SUBST')},
 {'approved': '2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
  'bnc-clean2.num': '5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
  'bnc-doc.num.xz': 'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
  'document_identity': '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0',
  'edition.zip': '5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
  'en_lookup.gz': '8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',
  'matched_bags': 'b462b93d597c59081ded60dd8a7c7e19b683b2234fd23acaa795b2b7a6d19c39'},
 '4ef60a74f30a010a06c89c960b49e0cf9e8cfa4dbcb7fdb4c35a7c15fdfc32a9',
 'a15251471474691e0895ae462f7e535266463b3dc31f8d5450dbd90f6b12fe1e'),
    'c934ad86070802a90e8fa6476a9a5782ed6d25ff248ea168471126b39dcd2c9b': ({'actor': (1538, 4, 'SUBST'),
  'anniversary': (12481, 3, 'SUBST'),
  'claimant': (2727, 4, 'SUBST'),
  'congress': (4949, 2, 'SUBST'),
  'creator': (3081, 2, 'SUBST'),
  'currency': (3261, 4, 'SUBST'),
  'format': (4402, 4, 'SUBST'),
  'gratitude': (5188, 3, 'SUBST'),
  'habitat': (5243, 2, 'SUBST'),
  'incorrect': (9954, 4, 'ADJ'),
  'infect': (1130, 3, 'VERB'),
  'insect': (10403, 4, 'SUBST'),
  'interface': (335, 4, 'SUBST'),
  'laboratory': (5814, 4, 'SUBST'),
  'modest': (7621, 2, 'ADJ'),
  'nutrient': (8354, 3, 'SUBST'),
  'purity': (9644, 3, 'SUBST'),
  'stringent': (11228, 3, 'ADJ'),
  'tenure': (11749, 3, 'SUBST'),
  'textile': (11988, 3, 'SUBST'),
  'tractor': (12139, 3, 'SUBST')},
 {'approved': '2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
  'bnc-clean2.num': '5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
  'bnc-doc.num.xz': 'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
  'control_tier': 'exact_disjoint_original_document_controls_plus_target_count_not_whole_bags',
  'document_identity': '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0',
  'edition.zip': '5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
  'en_lookup.gz': '8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'},
 'eb360b33f3cf992f6cdf166cc1968f8eec413163172558282717f5971a91a729',
 'b590d3f1a914b35ab6a40458d2cd72645d2a2fc15207423bce086881cd3488fc'),
    'c82c90fcaa736fcd4cbea71e4407e8b140e81f9fe994ec522aec2c08d9efc7dd': ({'compensate': (8811, 3, 'VERB'),
  'conform': (4403, 3, 'VERB'),
  'contravene': (993, 4, 'VERB'),
  'creed': (3141, 2, 'SUBST'),
  'curate': (3327, 2, 'SUBST'),
  'cursor': (3260, 1, 'SUBST'),
  'dedicate': (3656, 3, 'VERB'),
  'deform': (4404, 4, 'VERB'),
  'dignity': (3765, 4, 'SUBST'),
  'elaborate': (5816, 3, 'ADJ'),
  'existence': (3973, 3, 'SUBST'),
  'expedite': (259, 3, 'VERB'),
  'expenditure': (8819, 3, 'SUBST'),
  'faction': (1115, 4, 'SUBST'),
  'fragile': (4491, 3, 'ADJ'),
  'habitual': (5242, 2, 'ADJ'),
  'impede': (261, 3, 'VERB'),
  'incur': (3255, 4, 'VERB'),
  'innate': (7906, 4, 'ADJ'),
  'insoluble': (10828, 3, 'ADJ'),
  'interdisciplinary': (347, 4, 'ADJ'),
  'interpersonal': (339, 4, 'ADJ'),
  'naval': (8020, 3, 'ADJ'),
  'numerator': (8310, 4, 'SUBST'),
  'numerical': (8304, 4, 'ADJ'),
  'numerous': (8305, 3, 'ADJ'),
  'nutritious': (8355, 3, 'ADJ'),
  'perjury': (5716, 1, 'SUBST'),
  'procure': (3331, 2, 'VERB'),
  'retrospective': (10969, 4, 'ADJ'),
  'scribble': (475, 3, 'VERB'),
  'soloist': (10773, 2, 'SUBST'),
  'sonnet': (10898, 3, 'SUBST'),
  'tendency': (11841, 4, 'SUBST'),
  'unanimous': (1783, 3, 'ADJ')},
 {'approved': '2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f',
  'bnc-clean2.num': '5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
  'bnc-doc.num.xz': 'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
  'control_tier': 'exact_disjoint_original_document_controls_plus_target_count_not_whole_bags',
  'document_identity': '6b0cf2a6abbe1f290037483959159a145b8b9272fc4c33d43c8d1969249d4af0',
  'edition.zip': '5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
  'en_lookup.gz': '8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'},
 '0eadb3c03196e7119af04b960a879469b354f39834cc4efd794a6b64a20b2812',
 '0eadb3c03196e7119af04b960a879469b354f39834cc4efd794a6b64a20b2812')
}
# Separately reviewed cached contexts, pinned to the exact post-memorial index.
REVIEWED['0892343a449c21e86c2d27038a3d87bcf066789c9ac65deba81c6b276a9ffc29'] = (
    {'aperitif': (957, 2, 'SUBST'),
     'archaism': (1914, 1, 'SUBST'),
     'assimilation': (10711, 3, 'SUBST'),
     'benevolent': (12763, 2, 'ADJ'),
     'bisect': (10395, 2, 'VERB'),
     'commemoration': (6951, 1, 'SUBST'),
     'corporeal': (3025, 1, 'ADJ'),
     'denture': (3540, 1, 'SUBST'),
     'desolate': (10768, 1, 'ADJ'),
     'ferric': (4110, 2, 'ADJ'),
     'ferromagnetic': (4114, 3, 'ADJ'),
     'formative': (4413, 1, 'ADJ'),
     'gradation': (4946, 2, 'SUBST'),
     'habitation': (5245, 2, 'SUBST'),
     'indentation': (3548, 1, 'SUBST'),
     'instant': (11145, 2, 'ADJ'),
     'interconnect': (331, 1, 'VERB'),
     'intercontinental': (332, 1, 'ADJ'),
     'interdependent': (334, 2, 'ADJ'),
     'interstate': (342, 2, 'ADJ'),
     'jurisprudence': (5714, 1, 'SUBST'),
     'malevolent': (12764, 1, 'ADJ'),
     'numeral': (8303, 1, 'SUBST'),
     'oculist': (130, 2, 'SUBST'),
     'orifice': (1142, 1, 'SUBST'),
     'pedestal': (267, 1, 'SUBST'),
     'pendant': (8804, 1, 'SUBST'),
     'postscript': (471, 4, 'SUBST'),
     'pretext': (11991, 4, 'SUBST'),
     'proscribe': (473, 1, 'VERB'),
     'remembrance': (6946, 2, 'SUBST'),
     'sonic': (10888, 1, 'ADJ'),
     'statically': (11147, 1, 'ADV'),
     'tenable': (11747, 3, 'ADJ'),
     'travesty': (12565, 1, 'SUBST'),
     'venue': (1014, 4, 'SUBST'),
     'versatile': (12471, 1, 'ADJ')},
    {**{k:v for k,v in PINS.items() if k != "matched_bags"},
     "control_tier":"exact_disjoint_original_document_controls_plus_target_count_not_whole_bags"},
    '6f9665c00a97fff4af8cd85964d0da755ab5dd201e38b2b99b707ca282999933',
    '6f9665c00a97fff4af8cd85964d0da755ab5dd201e38b2b99b707ca282999933',
)

# Additional exact contexts from the same authorized cached loci; five profiles were untouched by the intervening waves.
REVIEWED['20dbb78d4ef1efae1a3390e03c98fba735f8b69ab2c319b07da2484dc15b1106'] = (
    {'deposit': (9136, 2, 'SUBST'),
     'interpret': (341, 4, 'VERB'),
     'mercenary': (7071, 5, 'SUBST'),
     'mortgage': (905, 2, 'SUBST'),
     'version': (12470, 2, 'SUBST')},
    {**{k:v for k,v in PINS.items() if k != "matched_bags"},
     "control_tier":"exact_disjoint_original_document_controls_plus_target_count_not_whole_bags"},
    'b6ad8ff8307cd29a93961b17645651a953fc3c51976603a55e8659183d20425c',
    'b6ad8ff8307cd29a93961b17645651a953fc3c51976603a55e8659183d20425c',
)

# Finalized additional seven approved context mappings on the role-reviewed predecessor.
REVIEWED['0a193be5ad7d528b855b20d73d68bc2ae478b4063b26b5aedc38340dda27aa2d'] = (
    {'affect': (1087, 1, 'VERB'),
     'discourse': (3267, 2, 'SUBST'),
     'interchange': (352, 1, 'VERB'),
     'motor': (738, 2, 'VERB'),
     'sacrifice': (1157, 3, 'SUBST'),
     'stance': (11149, 1, 'SUBST'),
     'sustain': (11758, 4, 'VERB')},
    {**{k:v for k,v in PINS.items() if k != "matched_bags"},
     "control_tier":"exact_disjoint_original_document_controls_plus_target_count_not_whole_bags"},
    '2ff5797de13ce6392ff57909c968dfa6dc739451e3326469df8542cf3c60fe57',
    '2ff5797de13ce6392ff57909c968dfa6dc739451e3326469df8542cf3c60fe57',
)

def apply(p):
    labels, pins, baseline, reference = REVIEWED[p.delta_sha]
    if digest(p.delta)!=p.delta_sha: raise ValueError("reviewed packet changed")
    if digest(p.index)!=baseline: raise ValueError("model/frequency baseline changed")
    x=json.loads(gzip.decompress(p.delta.read_bytes()))
    assert x["schema"]=="stage643-bnc-linked-doc-lexical-floors-round-before-lookup/1" and x["pins"]==pins
    assert x["reference_index"]==reference
    assert x["source_metrics"]=={'complete_approved_spelling_rows': 79804, 'round_after_lookup_exact': 65509, 'round_each_raw_contributor_exact': 69166}
    assert {q["word"] for q in x["rows"]}==set(labels) and len(x["rows"])==len(labels)
    if p.out.exists(): raise FileExistsError(p.out)
    old=dbread(p.index)
    sources={i:json.loads(d)["lock"] for i,d in old.execute("select id,payload from ipm_source where language='en'")}
    assert sources[SRC]["sha256"]==LOCK
    findings=[]
    with tempfile.TemporaryDirectory(dir=p.out.parent,prefix=".bnc-pos-round-form-") as work:
        scratch=Path(work)/"index.sqlite"
        c=sqlite3.connect(scratch); old.backup(c); c.execute("pragma foreign_keys=on")
        with c:
            for r in x["rows"]:
                w=r["word"]; n,count,pos=labels[w]; i=f"et11:lexeme:{n}"; m=f"et11:membership:{n}"; s=f"et11:sense:{n}"
                assert (r["lexeme"],r["membership_scope"],r["sense_locator"])==(i,m,s)
                assert (r["language"],r["source"],r["source_sha256"],r["source_pos"])==("en",SRC,LOCK,pos)
                assert r["document_ledger_sha256"]=="c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040"
                assert r["official_XML_archive_sha256"]=="5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5"
                assert r["scope"]=="verified_lexeme_not_sense" and not r["sense_IPM_certified"] and not r["outside_horizon_changed"]
                raw={w:n for _,w,n in r["raw_contributors"]}; assert len(raw)==len(r["raw_contributors"])
                locs=r["safe_loci"]; assert len({(a,b) for a,b,*_ in locs})==len({z[2] for z in locs})==len(locs)
                tot=Counter()
                for _,word,line,literal,tagged in locs:
                    assert word in raw and line>0 and 0<tagged<=literal
                    tot[word]+=literal
                assert all(0<amount<=raw[word] for word,amount in tot.items())
                excluded=r["global_exclusion_budget"]
                assert all(q==pos and word.casefold() in raw and (not tag or tag=="NP0" or "-" in tag) and num>0 for q,tag,word,num in excluded)
                assert sum(z[4] for z in locs)-sum(z[-1] for z in excluded)==r["strict_lower_bound_typed_count"]==count
                lo,hi=r["IPM"]; assert D(str(lo))==(D(count)*M/DEN).quantize(Q,rounding=ROUND_DOWN)
                assert D(str(hi))==sum((D(x)*M/DEN).quantize(Q,rounding=ROUND_HALF_UP) for x in raw.values())
                assert r["exact_rounded_contributor_totals_micro"]==[[j,f,int((D(x)*M/DEN).quantize(Q,rounding=ROUND_HALF_UP)*M)] for j,f,x in r["raw_contributors"]]
                row=c.execute("select m.id,m.sense_id,m.family,l.word,b.model_id,m.payload from membership m join lexical_identity l on l.id=m.lexeme_id join binding b on b.membership_id=m.id where m.lexeme_id=?",(i,)).fetchall()
                assert len(row)==1 and row[0][:5]==(m,s,r["family"],w,r["model"])
                mp=json.loads(row[0][5]); assert mp["gloss"]==r["archive_gloss"] and mp["authority"]=="exact_confirmed_archive_scope"
                assert r["native"]==dict(authority=mp["authority"],evidence_locators=mp.get("evidence_locators",[]),binding_source=mp.get("source"))
                offsets=r["frozen_xml_offsets"]
                assert len(offsets)==count==len({tuple(z[:4]) for z in offsets})
                assert Counter((z[0],z[4],z[6],z[7]) for z in offsets)==Counter({tuple(z[:4]):z[4] for z in locs})
                assert not c.execute("select 1 from owner_model_resolution where scope=?",(m,)).fetchone()
                assert not c.execute("select 1 from residual where id=?",(m,)).fetchone()
                assert c.execute("select id from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall()==[(i,)]
                f0,f1,v=c.execute("select F_lower,F_upper,payload from ipm_lexeme where id=?",(i,)).fetchone()
                was=c.execute("select typed_frequency from binding where membership_id=?",(m,)).fetchone()[0]
                v=json.loads(v); assert not v["conflicts"] and v["IPM"][SRC]==r["prior_IPM"]
                assert [f0,f1]==r["before_F"] and v["IPM"][SRC][0]<lo<hi==v["IPM"][SRC][1]
                e,pt=c.execute("select evidence,lexical_point_ipm from ipm_lexeme_source where source_id=? and lexeme_id=?",(SRC,i)).fetchone()
                e=json.loads(e); assert pt is None and not e["sense_IPM_certified"]
                evidence={k:y for k,y in r.items() if k not in ("safe_loci","global_exclusion_budget","frozen_xml_offsets")}
                evidence["linked_locus_count"]=len(locs)
                evidence["loci_sha256"]=hashlib.sha256(canon(locs).encode()).hexdigest()
                evidence["global_excluded_count"]=sum(z[-1] for z in excluded)
                evidence["full_packet_sha256"]=p.delta_sha
                v["IPM"][SRC]=[lo,hi]; v["source_evidence"].append(evidence); e["proofs"].append(evidence)
                v["source_F"],v["categories"]=recalc(sources,v["IPM"]); v["F"]=v["source_F"]
                for _,lim in v["legacy_F_constraints"]:
                    v["F"]=intersect(v["F"],lim); assert v["F"] is not None
                assert v["F"]==r["after_F"] and v["F"][0]>f0 and v["F"][1]<=f1+1e-10
                v["typed_frequency"]=True
                c.execute("update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state='verified_exact_contextual_lexical_floor',evidence=? where source_id=? and lexeme_id=?",(lo,hi,canon(e),SRC,i))
                c.execute("update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?",(*v["F"],canon(v),i))
                c.execute("update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id=?",(*v["F"],m))
                findings.append(dict(lexeme=i,word=w,before_F=[f0,f1],after_F=v["F"],source_IPM=[lo,hi],new_typed_profile=not bool(was)))
        assert c.execute("pragma integrity_check").fetchall()==[("ok",)]
        assert not c.execute("pragma foreign_key_check").fetchall()
        for table in ("membership","lexical_identity","residual","owner_model_resolution","ipm_spelling","ipm_source"):
            sql="select * from "+table+" order by 1,2"
            assert c.execute(sql).fetchall()==old.execute(sql).fetchall()
        assert c.execute("select membership_id,model_id from binding order by 1,2").fetchall()==old.execute("select membership_id,model_id from binding order by 1,2").fetchall()
        c.close();old.close();os.replace(scratch,p.out)
    out={"schema":"stage643-bnc-linked-doc-applied/1","input_index_sha256":digest(p.index),"delta_sha256":p.delta_sha,"output_sha256":digest(p.out),
         "membership_changes":0,"model_binding_changes":0,"protected_changes":0,"new_positive_points":0,
         "counts":{"new_contextual_lower_bounds":len(findings),"new_typed_profiles":sum(r["new_typed_profile"] for r in findings)},"lexeme_changes":findings}
    p.out.with_suffix(".json").write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+"\n")
    print(json.dumps(out["counts"],sort_keys=True))

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for a in ("index","delta","out"):p.add_argument("--"+a,type=Path,required=True)
    p.add_argument("--delta-sha",required=True)
    apply(p.parse_args())
