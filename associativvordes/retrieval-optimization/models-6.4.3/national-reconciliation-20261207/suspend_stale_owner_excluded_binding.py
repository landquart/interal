#!/usr/bin/env python3
"""Reapply one exact prior owner decision in the experimental projections only."""
import argparse, hashlib, json, os, shutil, sqlite3, tempfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require

SCOPE='et11:membership:1127'; LEX='et11:lexeme:1127'; SENSE='et11:sense:1127'
MODEL='stage643:model:fac:en:latin-pivot:facticius'; FAMILY='et11:family:fac'
TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
OWNER_SHA='f879ee6b5b8aaf402a18cf26460bf46e3677a2dfd84b5bab78017a460cb273bf'
def textsha(x): return hashlib.sha256(x.encode()).hexdigest()

def changes(c,guard, lane):
    row=c.execute('select * from membership where id=?',(SCOPE,)).fetchone()
    require(row and row[:5]==(SCOPE,LEX,SENSE,FAMILY,'en'),'member exact scope drift')
    binding=c.execute('select * from binding where membership_id=?',(SCOPE,)).fetchone()
    g=guard['projection'][lane]
    require(tuple(g['binding'])==binding and textsha(row[-1])==g['membership_payload_sha256'],'member or binding bytes differ')
    p=json.loads(row[-1]); raw=guard['dictionary']
    require(p['word']=='fetish' and 'an amulet or a talisman' in p['gloss'] and
            'ruwiktionary@'+raw['source_sha256']+':'+str(raw['line']) in p['source']['archive_source_refs'],'source exact archive scope drift')
    require(not c.execute('select 1 from owner_model_resolution where canonical_binding=? or scope=? or instr(payload,?)',
            (SCOPE,SCOPE,SCOPE)).fetchone(),'owner resolution may supersede')
    require(not c.execute('select 1 from restored_binding_provenance where scope=?',(SCOPE,)).fetchone(),'unexpected restoration references')
    require(not c.execute('select 1 from suspended_experimental_binding where scope=?',(SCOPE,)).fetchone(),'already suspended')
    require(not c.execute('select 1 from residual where id=?',(SCOPE,)).fetchone(),'already in residual')
    m=c.execute('select payload from model where id=?',(MODEL,)).fetchone()[0]
    require(textsha(m)==g['model_def_sha256'],'model predecessor drift')
    mp=json.loads(m)
    mp2=mp|{'candidates':[x for x in mp['candidates'] if x['lexeme']!=LEX]}
    require(len(mp['candidates'])-len(mp2['candidates'])==1 and
            any(x['scopes']==[SCOPE] and x['lexeme']==LEX for x in mp['candidates']),'another exact scope covered')
    for key in ('working_representative','conditional_representative'):
        require(not mp.get(key) or mp[key].get('lexeme')!=LEX,'unsupported predecessor representative in original model')
    proof=mp2['proof'].copy()
    require(proof.get('representative_lexeme')!=LEX,'unexpected original model representative')
    # Preserve the old archive-only provenance. Only active candidate lists
    # are changed. Old model JSON is retained in the rollback evidence.
    for key in ('open_competitors','possible_lexemes'):
        proof[key]=[x for x in proof[key] if x!=LEX]
    mp2['proof']=proof
    ranks={}
    for t in TABS:
        v=g['rank'][t]
        query=c.execute(f'select payload from {t} where model=?',(MODEL,)).fetchone()[0]
        pool=c.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,MODEL)).fetchone()[0]
        require((textsha(query),textsha(pool))==(v['rank_predecessor_sha'],v['pool_predecessor_sha']),'rank predecessor drift')
        a,b=json.loads(query),json.loads(pool)
        require(not a[KEY] and not b['strict_recorded_representative'] and a['documented_representative']==LEX
                and not (b['global_certified'] or b['coverage_complete']),'original scoped winner state drift')
        cand=[x for x in a['documented_candidates'] if x['lexeme']!=LEX]
        require(len(cand)==1 and cand[0]==v['next_documented_representative'],'remaining exact candidate drift')
        win=cand[0]; floor=win['F'][0]; rough=win['F']
        held=[q for q in b['recorded_competitors'] if q[-1]>=floor]
        require(held and held==v['remaining_open_after_correction_preview'],'comparison proof drift')
        aa=a|{'documented_candidates':cand,'possible_documented_representatives':[win['lexeme']],
              'documented_representative':win['lexeme'],'frequency_bounds':rough,
              'current_recorded_pool_status':'recorded_competitor_not_strictly_bounded',
              'new_or_changed_model_competitor_coverage_requires_recheck':a['new_or_changed_model_competitor_coverage_requires_recheck']}
        bb=b|{'possible_documented_representatives':[win['lexeme']],'documented_representative':win['lexeme'],
              'representative_F_lower':floor,'unbounded_or_overlapping_recorded_competitors':held,
              'status':'recorded_competitor_not_strictly_bounded'}
        # The previous public proof is not global; represent all competitors,
        # including possible native descendants, exactly as received.
        ranks[t]=(a,aa,b,bb)
    return dict(binding=binding,old_model=mp,new_model=mp2,ranks=ranks)

def apply(c, x, guard_sha):
    note=dict(scope=SCOPE,reason='exact preexisting owner exclusion of correspondence',status='protected_owner_exclusion_applied_to_experiment',
              source_audit_sha256=guard_sha,keep_archived_membership_and_frequency=True,automatic_reopening=False)
    c.execute('pragma foreign_keys=on')
    c.execute('begin immediate')
    c.execute('create table stage643_owner_scope_reapplication(id text primary key,payload text not null) without rowid')
    c.execute('insert into stage643_owner_scope_reapplication values(?,?)',(SCOPE,canon(dict(note=note,old_model=x['old_model'],prior_ranks=x['ranks']))))
    c.execute('insert into suspended_experimental_binding values(?,?,?,?,?)',
              (SCOPE,MODEL,canon(x['binding']),canon({'proof_sha256':guard_sha,'previous_restored_provenance':None}),canon(note)))
    c.execute('delete from binding where membership_id=?',(SCOPE,))
    c.execute('insert into residual values(?,?,?)',(SCOPE,canon(note|{'id':SCOPE,'word':'fetish','language':'en','disposition':note['status']}),1))
    c.execute('update model set payload=? where id=?',(canon(x['new_model']),MODEL))
    for t,(_,a,__,b) in x['ranks'].items():
        c.execute(f'update {t} set payload=? where model=?',(canon(a),MODEL))
        c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(b),t,MODEL))
    c.commit()
    require(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),
            'output integrity failure')

def main():
    a=argparse.ArgumentParser()
    a.add_argument('lane',choices=['less','cond']);a.add_argument('index',type=Path)
    a.add_argument('owner_audit',type=Path);a.add_argument('receipt',type=Path)
    a.add_argument('--apply',type=Path);a.add_argument('--expected-audit-sha',required=True)
    q=a.parse_args(); g=json.loads(q.owner_audit.read_text())
    sha=digest(q.index); gsha=digest(q.owner_audit)
    require(gsha==q.expected_audit_sha and g.get('current_owner_store_no_positive_supersession_verified') is True
            and g['scope']==SCOPE and g['lexeme']==LEX and g['sense']==SENSE and g['family']==FAMILY and g['model']==MODEL
            and g['owner_source_sha256']==OWNER_SHA,'exact owner authority/supersession audit missing')
    d=g['decision']
    require((d['authority'],d['candidate'],d['decision'],d['owner_instruction'],d['family'],d['language'],d['correspondence'])==
            ('owner_explicit','E:2405:83044','excluded','оба исключить','fac','en','fet-'),
            'owner policy differs')
    with sqlite3.connect(q.index.resolve().as_uri()+'?mode=ro',uri=True) as db:
        x=changes(db,g,q.lane)
    out=dict(input_sha256=sha,approved_scope_sha256=gsha,exact_scope=SCOPE,mode='dry_run',new_documented_candidate='factitious',
             binding_suspend=1,new_global_or_strict_representatives=0,original_lexical_and_frequency_data_preserved=True)
    if q.apply:
        require(not q.apply.exists(),'output exists')
        q.apply.parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=q.apply.parent) as tmp:
            dst=Path(tmp)/'index.sqlite'
            shutil.copyfile(q.index,dst)
            with sqlite3.connect(dst) as c:
                apply(c,x,gsha)
            require(digest(q.index)==sha,'input changed')
            os.replace(dst,q.apply)
        out.update(output_sha256=digest(q.apply),mode='applied')
    q.receipt.write_text(canon(out)+'\n')

if __name__=='__main__': main()
