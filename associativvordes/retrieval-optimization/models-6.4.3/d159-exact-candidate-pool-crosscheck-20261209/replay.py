"""Reconcile D157 candidate identities against V181 and both older V154 pools."""
import gzip
import hashlib
import json
import sqlite3
import sys
import zipfile
from pathlib import Path

def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def need(ok,message):
    if not ok: raise ValueError(message)
def records(z,lane,suffix):
    rel=f'handoff-{lane}/{lane}-{suffix}.jsonl.gz'
    data=z.read(rel)
    manifest=json.loads(z.read('SHA256SUMS.json'))
    pin=manifest.get(rel)
    if isinstance(pin,str): need(hashlib.sha256(data).hexdigest()==pin,'archive entry hash drift')
    return list(map(json.loads,gzip.decompress(data).splitlines()))
def build(original_v154,exact_v181,draft,new_source_dir,out):
    need(sha(original_v154)=='10acdb4cec071f85e797b2c7f04a2199803405ddbaee54298c4bdc7e690b2cd4','wrong V154 archive')
    need(sha(exact_v181)=='611632491b657da119b343ca714a10fbf800e0ab1efe8a93c129ee3ec7153a01','wrong V181 recovered-only tables')
    need(sha(draft)=='541cbed4e652177b4294e5a98333f989fcee6ec34070afc9a66612ccaa1e8abf','wrong scope draft')
    a=json.loads(draft.read_bytes())
    proofs={}
    key_rows=[]
    with sqlite3.connect(exact_v181.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        db.execute('PRAGMA query_only=ON')
        routes=[json.loads(p) for (p,) in db.execute('SELECT payload FROM stage643_v181_comparison_routes')]
        for g in a['new_documentary_formation_proposals']:
            for row in g['exact_scopes']:
                fam,k,source=row['scope_key']
                (payload,)=db.execute('SELECT payload FROM stage643_v181_reconciled_census WHERE id=?',(k,)).fetchone()
                r=json.loads(payload)
                hits=[s for s in r['slots'] if s['source']==source]
                need(r['family']==fam and r['reference']==row['reference'] and r['language']==g['language'],'scope metadata changed')
                need(len(hits)==1 and hits[0]['status']=='undecided' and not hits[0]['proofs'] and not hits[0]['holds'],'unexpected exact scope status')
                need(not any(x['census_key']==k for x in routes),'already routed by V181; do not duplicate')
                key_rows.append((r['language'],fam,k,row['reference'],source))
                proofs.setdefault(g['dependency_batch'],set()).add((r['language'],fam,k,row['reference']))
    new_pins={'development-identities.jsonl.gz':'4558e6aa6dd0ef38a0a0fe793eb49eb460861eed3a705ede3b659de20a5a3a2a',
              'lexeme-source-observations.jsonl.gz':'c1f7dce6ded6bd8ff9203fe62989678d23df9a752c1d3aa167aaab583b3f2461'}
    current_record_counts={}
    names={(lg,ref.split('\t')[0]) for lg,_,_,ref,_ in key_rows}
    for path,pin in new_pins.items():
        src=new_source_dir/path
        need(sha(src)==pin,'wrong published identity/frequency stream')
        with gzip.open(src,'rt',encoding='utf-8') as f:
            current_record_counts[path]=sum((row['language'],row['word']) in names for row in map(json.loads,f))
    need(all(n==0 for n in current_record_counts.values()),'new upstream rows require exact applicability review')
    result={}
    with zipfile.ZipFile(original_v154) as z:
        for lane in ['less','cond']:
            cs={r['census_key']:r for r in records(z,lane,'v154-source-census')}
            models=records(z,lane,'model-census')
            live=records(z,lane,'v154-live-competition')
            indexed={}
            for r in live:
                if r['kind']=='external' and r.get('v154_census_key'): indexed.setdefault((r['language'],r['family'],r['v154_census_key'],r['ref']),[]).append(r)
            prior=[]
            for lg,fa,ck,ref,src in key_rows:
                old=cs[ck]
                need((old['family'],old['language'],old['reference'])==(fa,lg,ref),'V154 census metadata mismatch')
                need(sum(s['source']==src for s in old['slots'])==1,'V154 source scope did not match exactly')
            for g in a['new_documentary_formation_proposals']:
                name=g['dependency_batch']
                group=sorted(proofs[name]); group_family=g['family']; lang=g['language']
                heads={m['model'] for m in models if (m['language'],m['family'])==(lang,group_family)}
                limit=8 if lang=='en' else 10
                need(len(heads)==limit,'V154 model namespace drift')
                forbidden='stage643:model:st:en:latin-pivot:stabilis' if lang=='en' else 'stage643:model:pon:de:latin-pivot:positio'
                for key in group:
                    h=indexed.get(key)
                    need(h is not None and len(h)==1,'historical comparator ambiguity')
                    r=h[0]
                    need(r['model']==forbidden,'archive comparator belongs elsewhere')
                    u,f=r['current_F_upper'],r['confirmed_F_floor']
                    need(isinstance(f,(int,float)) and isinstance(u,(int,float)) and u<f,'old pool no longer strictly bounded')
                    prior.append({'typed_head':key[-1],'old_model':forbidden,'archived_ordinal':r['rank_ordinal'],
                        'archived_pool_sha256':r['pool_sha256'],'archived_F_upper':u,'archived_incumbent_F_lower':f,
                        'old_only_strict_margin':f-u,'new_model_interval':None,'replacement_model_admission':False})
            result[lane]={'archived_model_count':len(models),'historical_strict_comparisons':prior,
                'pon_de_actual_historical_ids':sorted(m['model'] for m in models if m['family']=='et11:family:pon' and m['language']=='de')}
    need(len(key_rows)==10 and all(len(r['historical_strict_comparisons'])==8 for r in result.values()),'wrong match count')
    report={'source_scope_matches_each_lane':10,'typed_head_comparisons_each_lane':8,'v181_published_scope_routes_found':0,
      'conclusion':'Removing these already strictly bounded historical head competitors would not change the recorded V154 incumbents; this does not certify any V181 winner or rank a new model.',
      'new_identity_frequency_exact_head_matches':current_record_counts,'new_identity_frequency_input_pins':new_pins,
      'registered_target_models':0,'registry_mutations':0,'membership_mutations':0,'rank_mutations':0,'frequency_writes':0,
      'worklist_open_unchanged':44,'historical_projections_kept_separate':result,
      'sha256':dict(v154=sha(original_v154),v181_recovered=sha(exact_v181),d157_proposals=sha(draft))}
    with out.open('x') as f: json.dump(report,f,sort_keys=True,ensure_ascii=False,indent=2);f.write('\n')
if __name__=='__main__': build(*map(Path,sys.argv[1:]))
