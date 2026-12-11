"""Read-only, lossless census of recorded rank edges touching the national frontier."""
from collections import Counter,defaultdict
import argparse,hashlib,json,math,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument('database',type=Path)
p.add_argument('out',type=Path)
a=p.parse_args()
physical='067890256adb024011d64a7c7ab83b587bd6b7576685e185959adcd9ba1f1fde'
with a.database.open('rb') as f:
    assert hashlib.file_digest(f,'sha256').hexdigest()==physical
dump=lambda o: json.dumps(o,sort_keys=True,ensure_ascii=False,separators=(',',':'))
digest=lambda o: hashlib.sha256(o.encode()).hexdigest()
tabs={'stage643_model_rank','stage643_working_rank'}
rank=defaultdict(dict)
index=defaultdict(set)
external_non_typed=0
with sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
    db.execute('pragma query_only=ON')
    db.execute('pragma temp_store=MEMORY')
    for model,table,payload in db.execute('SELECT model,rank_table,payload FROM stage643_current_recorded_pool ORDER BY model,rank_table'):
        x=json.loads(payload)
        if x['language'] not in {'en','de','ru'}: continue
        assert model==x['model'] and table in tabs
        rank[model][table]=(x,digest(payload))
        for kind,name,old,cap in x['recorded_competitors']:
            if kind=='external':
                if name.count("\t")!=1:
                    external_non_typed+=1
                    continue
                assert all(isinstance(z,(int,float)) and math.isfinite(z) and 0<=z<=100 for z in [old,cap])
                index[(x['language'],x['family'],name)].add(model)
    scopes={}
    edge_scopes=defaultdict(list)
    for cid,slot,ref,val in db.execute('''
        WITH live AS MATERIALIZED(SELECT census_id,source_slot,reference,exact_whole_slot_status FROM stage643_v390_effective_scope_formation)
        SELECT c.census_id,c.source_slot,c.reference,k.payload
        FROM live c JOIN stage643_v181_reconciled_census k ON k.id=c.census_id
        WHERE c.exact_whole_slot_status='undecided'
        ORDER BY c.census_id,c.source_slot
        '''):
        x=json.loads(val)
        s=x['slots'][slot]
        assert s['source'] and not s['holds'] and x['reference']==ref
        key=(cid,slot); assert key not in scopes
        lk=(x['language'],x['family'],ref)
        models=sorted(index[lk])
        for model in models: edge_scopes[(*lk,model)].append(list(key))
        cf=s.get('conditional_formation') or {}
        hints={z for z in [s.get('v156_structural_model'),cf.get('model'),cf.get('proposed_model'),x.get('whole_typed_model')] if z in rank}
        hints.update(t['model'] for t in cf.get('anchors',[]) if t.get('model') in rank)
        scopes[key]=dict(census_id=cid,view_slot=slot,exact_source=s['source'],source_census_sha256=digest(val),language=x['language'],family=x['family'],typed_head=ref,scope_hint_models=sorted(hints),already_recorded_head_models=models,
                         missing_metadata_join=sorted(set(models)-hints),no_exact_admission_inferred=True)
    records=[]
    for (lang,fam,ref,mo),keys in sorted(edge_scopes.items()):
        proj={}
        for tab,(x,h) in sorted(rank[mo].items()):
            assert x['language']==lang and x['family']==fam
            rows=[r for r in x['recorded_competitors'] if r[:2]==['external',ref]]
            if not rows:
                proj[tab]=dict(status='edge_absent')
                continue
            cap=max(r[3] for r in rows)
            lower=x['representative_F_lower']
            lead=x['documented_representative']
            if lower is not None:assert math.isfinite(lower) and 0<=lower<=100
            strict=lead is not None and lower is not None and cap<lower
            proj[tab]=dict(status='strictly_dominated_for_documented_incumbent' if strict else 'overlap_or_no_documented_incumbent',
                           recorded_rows=rows,current_cap=cap,incumbent_lower=lower,incumbent=lead,prior_rank_payload_sha256=h)
        assert set(proj)==tabs
        agree=len({(c['status'],c.get('current_cap'),c.get('incumbent_lower'),dump(c.get('incumbent'))) for c in proj.values()})==1
        records.append(dict(language=lang,family=fam,typed_head=ref,model=mo,covered_search_scope_keys=keys,rank_projections=proj,
                            projections_agree=agree,not_a_new_model_binding=True))
    bylang=Counter(x['language'] for x in scopes.values())
    decisions=Counter(tuple(c['status'] for c in e['rank_projections'].values()) for e in records)
    strict='strictly_dominated_for_documented_incumbent'; overlap='overlap_or_no_documented_incumbent'
    assert bylang=={'en':33,'de':7}
    assert len(records)==30 and all(x['projections_agree'] for x in records)
    assert decisions=={(strict,strict):7,(overlap,overlap):23}
    assert sum(bool(x['missing_metadata_join']) for x in scopes.values())==30
result=dict(checkpoint='D390N',physical_sha256=physical,open_by_language=bylang,typed_recorded_head_edges=records,
            exact_open_scopes=list(scopes.values()),external_rows_with_no_typed_key=external_non_typed,strict_comparisons=7,overlap_or_no_incumbent=23,closure_count=0,
            limits=['Head comparisons are not exact source-scope attestations or frequency imports.',
                    'Dominating a recorded edge does not establish a model, top-five order, or completeness.',
                    'No source bands, canonical tables or ranks are written.'])
a.out.write_text(dump(result)+'\n',encoding='utf-8')
print(digest(dump(result)+'\n'))
