#!/usr/bin/env python3
"""Independent end-to-end scoped comparison to the exact user-supplied checkpoint."""
import argparse,collections,hashlib,itertools,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
ORIGIN={
 'less':'ace96e83dfd75e64e067e37a2aa75aaa8d7223a8b67520e64bcc36a1f97869a4',
 'cond':'d49ca7d64584c4efc9bc74c11d5d0bd7f4d3ac06024a8631bf17b8f4b20c0d88'}
LANG=('en','de','ru','fr','it','es')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
def counts(db,sc,l):
    s={}
    for t,col in [('model','model'),('membership','membership'),('lexical_identity','lexical_identity'),('ipm_lexeme','ipm_lexeme')]:
        s[col]=db.execute(f'select count(*) from {sc}.{t} where language=?',(l,)).fetchone()[0]
    s['bound_membership']=db.execute(f'''select count(*) from {sc}.binding b join {sc}.membership m on m.id=b.membership_id
                                         where m.language=?''',(l,)).fetchone()[0]
    stats=collections.Counter()
    for m,pr in db.execute(f"select model,payload from {sc}.stage643_model_rank where json_extract(payload,'$.language')=?",(l,)):
        r=json.loads(pr);stats['models_ranked']+=1
        stats['strict_recorded']+=bool(r.get(KEY)); stats['global_certified']+=bool(r.get('global_certified'))
    return s|dict(stats)
def native(db,lane):
    found={}
    for m,pr in db.execute("select model,payload from main.stage643_model_rank where json_extract(payload,'$.language') in ('en','de','ru')"):
        r=json.loads(pr)
        raw=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
        p=json.loads(raw)
        require(r.get(KEY)==p['strict_recorded_representative'] and r['current_recorded_pool_status']==p['status'] and
                bool(r['global_certified'])==bool(p['global_certified']),'current rank representation differs: '+m)
        if r.get(KEY):
            f=p['representative_F_lower']
            require(f is not None and all(x[3]<f for x in p['recorded_competitors']), 'non-strict interval certification: '+m)
        found[m]=(r,p)
    correction='stage643_owner_postroot_model_split'
    delta=0
    latest_legacy_states={}
    if db.execute("select 1 from main.sqlite_schema where name=?",(correction,)).fetchone():
        for old,payload in db.execute('select legacy_model,payload from '+correction):
            rec=json.loads(payload)
            children=set(rec['exact_scope_lookup'].values())
            require(rec['no_broad_prefix_alias'] and old not in found and children<=set(found) and len(children)>1,
                    'owner split targets not canonical or legacy aggregate kept')
            delta+=len(children)-1
    batch='stage643_owner_postroot_batch_model_split'
    if db.execute("select 1 from main.sqlite_schema where name=?",(batch,)).fetchone():
        for old,payload in db.execute('select legacy_model,payload from '+batch):
            rec=json.loads(payload)
            children=set(rec['exact_scope_routing'].values())-{old}
            alive=rec['legacy_model_survives']
            latest_legacy_states[old]=alive
            require(bool(children) and children<=set(found) and rec['lane']==lane,
                    'live scopes do not match exact owner post-root batch')
            delta+=len(children)-int(not alive)
    hx=batch+'_history'
    shared_created={}
    shared_actual={}
    if db.execute("select 1 from main.sqlite_schema where name=?",(hx,)).fetchone():
        for rev,old,payload in db.execute('select revision,legacy_model,payload from '+hx+' order by revision,legacy_model'):
            rec=json.loads(payload)
            children=set(rec['exact_scope_routing'].values())-{old}
            alive=rec['legacy_model_survives']
            latest_legacy_states[old]=alive
            require(bool(children) and children<=set(found) and rec['lane']==lane and rec['revision']==rev,
                    'live scopes do not match exact later owner post-root batch')
            shared=rec.get('new_shared_child_source_models')
            if shared is None:
                delta+=(0 if rec.get('continuing_into_existing_children')else len(children))-int(not alive)
            else:
                require(set(shared)==children and not rec.get('continuing_into_existing_children'),'unreconciled shared new-child create roles')
                delta-=int(not alive)
                for child,owners in shared.items():
                    key=(rev,child); owners=tuple(owners)
                    require(owners==tuple(sorted(set(owners))) and old in owners,'invalid shared creation owner roster')
                    if key not in shared_created:delta+=1
                    require(shared_created.setdefault(key,owners)==owners,'incompatible child creation scopes')
                    shared_actual.setdefault(key,set()).add(old)
    require(all(set(v)==shared_actual[k] for k,v in shared_created.items()),'incomplete shared creation lineage on national check')
    require(all((old in found)==alive for old,alive in latest_legacy_states.items()),'latest legacy state differs')
    require(len(found)==1695+delta,'current canonical national ranking count altered without an exact split')
    checks={}
    for model,word,expect_strict in [
           ('stage643:model:tag:de:latin-pivot:tactilis','taktil',True),
           ('stage643:model:tag:de:latin-pivot:tactus','Taktgefühl',False),
           ('stage643:model:viv:de:latin-pivot:vivarius','Vivarium',True),
           ('stage643:model:archa:en:neo-latin-pivot:archaea','archaean',True)]:
        r,p=found[model]
        if expect_strict:
            require(r[KEY],'prior validated strict modeled role regressed')
        else:
            require(not r[KEY] and any(x[:2]==['prior:archive_open','et11:membership:11448'] for x in p['recorded_competitors']),'Takt exact role frozen out')
        checks[model]=dict(expected_recorded_result=expect_strict,actual=bool(r[KEY]),descriptive_head=word)
    return checks
def check(a,b,lane):
    require(digest(a)==ORIGIN[lane],'not original task checkpoint')
    with sqlite3.connect(b.resolve().as_uri()+'?mode=ro',uri=True) as db:
        db.execute('attach ? as anchor',(a.resolve().as_uri()+'?mode=ro',))
        res={l:dict(before=counts(db,'anchor',l),after=counts(db,'main',l)) for l in LANG}
        untouched={}
        for l in ('es','fr','it'):
            s=hashlib.sha256(); n=0
            queries=[
              ('model','select * from {}.model where language=? order by id'),
              ('membership','select * from {}.membership where language=? order by id'),
              ('lexical_identity','select * from {}.lexical_identity where language=? order by id'),
              ('binding','select b.* from {0}.binding b join {0}.membership m on m.id=b.membership_id where m.language=? order by m.id'),
              ('ipm_lexeme','select * from {}.ipm_lexeme where language=? order by id'),
              ('ipm_sources_lexeme','select v.* from {0}.ipm_lexeme_source v join {0}.ipm_lexeme x on x.id=v.lexeme_id where x.language=? order by v.lexeme_id,v.source_id'),
              ('model_rank','select * from {}.stage643_model_rank where json_extract(payload,\'$.language\')=? order by model'),
              ('working_rank','select * from {}.stage643_working_rank where json_extract(payload,\'$.language\')=? order by model'),
            ]
            for name,q in queries:
                for x,y in itertools.zip_longest(db.execute(q.format('anchor'),(l,)),db.execute(q.format('main'),(l,))):
                    require(x==y,f'unapproved {l}:{name} change')
                    s.update((canon((name,x))+'\n').encode());n+=1
            untouched[l]={'ordered_table_rows':n,'sha256':s.hexdigest()}
        release=native(db,lane)
        require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),
                'invalid checkpoint or foreign key')
        q={t:db.execute(f'select count(*) from main.{t}').fetchone()[0] for t in
           ('stage643_national_residual_reconciliation','stage643_national_archive_reconciliation')}
        require(sum(q.values())==59 and list(q.values())==[36,23],'original exact archive coverage lost')
    return dict(lane=lane,original_sha256=digest(a),now_sha256=digest(b),by_language=res,untouched_other_language_records=untouched,
                national_regression_witnesses=release,original_residual_scope_census=q,closure_not_implied=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('original',type=Path);p.add_argument('now',type=Path);p.add_argument('lane')
    a=p.parse_args();print(canon(check(a.original,a.now,a.lane)))
