#!/usr/bin/env python3
"""Apply exact owner model review, preserve all original owner decisions and replay finite competition."""
import argparse,collections,json,os,sqlite3,sys,tempfile
from pathlib import Path
from propagate_confirmed_suffix_models import canon,check,dbread,digest,gzrows,write,BASE_SHA,FREQUENCY_SHA,LOCKS
from prepare_owner_review import INDEX_SHA, QUEUE_SHA, LATIN_SHA
DELTA_SHA='71023b6ea87fccc79ece143b042411f58de38470ab9911c3ee30d0dec8115e89'
def run(a):
    check(a.index,INDEX_SHA);check(a.base,BASE_SHA);check(a.frequency,FREQUENCY_SHA);check(a.delta,DELTA_SHA);check(a.queue,QUEUE_SHA)
    sys.path.insert(0,str(a.work));from model_frequency_proof_gate import select
    src=dbread(a.index);b=dbread(a.base);f=dbread(a.frequency)
    protected={i for i, in src.execute('select id from residual')};already={i for i, in src.execute('select membership_id from binding')}
    q={r['id']:r for r in gzrows(a.queue) if r['authority']=='owner_model_pending'};new={};aliases={};conflicts={};stats=collections.Counter();records=gzrows(a.delta)
    if len(q)!=39 or len(records)!=39 or {r['scope'] for r in records}!=set(q):raise ValueError('incomplete owner queue')
    for r in records:
        i=r['scope'];v=q[i]
        if i in protected or i in already:raise ValueError('invalid owner scope')
        x=b.execute('select decision_id,family_id,language,word,lexeme_id,sense_id,payload from owner_confirmed_membership where id=?',(i,)).fetchone()
        if not x or x[:6]!=(r['owner_decision_id'],r['family'],r['language'],r['word'],r['lexeme'],r['sense']) or json.loads(x[6])!=r['original_owner_membership']:raise ValueError('owner membership identity drift')
        d=b.execute('select family_id,status,payload from owner_decision where id=?',(x[0],)).fetchone()
        if not d or d[:2]!=(r['family'],'eligible') or json.loads(d[2])!=r['owner_decision']:raise ValueError('owner decision drift')
        if (r['lexeme'],r['family'],r['language'],r['word'])!=(v['lexeme'],v['family'],v['language'],v['word']):raise ValueError('queue drift')
        if r['membership_changed'] or r['frequency_transferred']:raise ValueError('prohibited change')
        prof=src.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(r['lexeme'],)).fetchone()
        if not prof or prof[:2]!=(r['language'],r['word']) or list(prof[2:])!=r['frequency_F']:raise ValueError('frequency identity drift')
        if r['review_status']=='reviewed_source_disagreement':
            if r['first_component_proven'] or r['documented_model'] or len(r['alternative_models'])<2:raise ValueError('conflict invalid')
            conflicts[i]=r;continue
        if not r['first_component_proven'] or not r['documented_model'] or not r['documented_first_component']:raise ValueError('missing proof')
        if src.execute('select family,language from model where id=?',(r['documented_model'],)).fetchone() not in (None,(r['family'],r['language'])):raise ValueError('model scope drift')
        same=src.execute('select m.id,b.model_id,json_extract(m.payload,\'$.documented_first_component\') from membership m join binding b on m.id=b.membership_id where m.family=? and m.lexeme_id=? and m.sense_id=? and m.language=?',(r['family'],r['lexeme'],r['sense'],r['language'])).fetchall()
        if r['review_status']=='existing_binding_alias':
            if same!=[(r['alias_target'],r['documented_model'],r['documented_first_component'])]:raise ValueError('invalid alias')
            aliases[i]=r
        elif r['review_status']=='documented' and not same and r['alias_target'] is None:new[i]=r
        else:raise ValueError('duplicate or invalid review status')
    stats.update(reviewed=len(records),confirmed=len(new)+len(aliases),aliases=len(aliases),documentary_conflicts=len(conflicts))
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent,prefix='.model-completion-') as tmp:
        dst=Path(tmp)/'index.sqlite';c=sqlite3.connect(dst);src.backup(c);c.execute('pragma foreign_keys=on')
        profiles={i:(lo,hi,json.loads(p)['typed_frequency']) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
        for i,r in sorted(new.items()):
            mid=r['documented_model'];fam=r['family'];lang=r['language']
            c.execute('insert or ignore into model values(?,?,?,?)',(mid,fam,lang,canon(dict(id=mid,family=fam,language=lang,prior_frontier=None,global_representative_certified=False))))
            if c.execute('select family,language from model where id=?',(mid,)).fetchone()!=(fam,lang):raise ValueError('model scope drift')
            value=(r['lexeme'],r['language'],r['word']);c.execute('insert or ignore into lexical_identity values(?,?,?)',value)
            if c.execute('select * from lexical_identity where id=?',(r['lexeme'],)).fetchone()!=value:raise ValueError('lexeme drift')
            c.execute('insert into membership values(?,?,?,?,?,?)',(i,r['lexeme'],r['sense'],r['family'],r['language'],canon(r)))
            c.execute('insert into binding values(?,?,?,?,?)',(i,r['documented_model'],*profiles[r['lexeme']]))
            c.execute('insert or ignore into ipm_scope values(?,?,?)',('binding',i,r['lexeme']))
            c.execute('insert into evidence_event(payload) values(?)',(canon({'type':r['authority'],'record':r}),))
        c.execute('create table owner_model_resolution(scope text primary key,status text not null,canonical_binding text references binding(membership_id),payload text not null)')
        for r in sorted(records,key=lambda r:r['scope']):
            i=r['scope'];target=i if i in new else r['alias_target'] if i in aliases else None
            c.execute('insert into owner_model_resolution values(?,?,?,?)',(i,r['review_status'],target,canon(r)))
            if i not in new:c.execute('insert into evidence_event(payload) values(?)',(canon({'type':r['review_status'],'record':r}),))
        # Recompute using the already materialized IPM profiles; no additional corpus scan.
        for i,lex in c.execute('select id,lexeme_id from membership').fetchall():c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id=?',(*profiles[lex],i))
        bound={i for i, in c.execute('select membership_id from binding')};resolved=bound|set(aliases);pools=collections.defaultdict(dict);rows=[]
        for i,p in f.execute('select scope,payload from pending order by scope'):
            r=json.loads(p)
            if i in conflicts:r.update(authority='owner_model_reviewed_conflict',review_status=conflicts[i]['review_status'],alternative_models=conflicts[i]['alternative_models'])
            if i not in resolved:pools[r['family'],r['language']][i]=r
        groups=collections.defaultdict(lambda:collections.defaultdict(list))
        for i,lex,s,w,mid in c.execute('select m.id,m.lexeme_id,m.sense_id,l.word,b.model_id from membership m join binding b on b.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id order by m.id'):groups[mid][lex].append((i,s,w))
        outside_path=a.work/'cross-source-model-frontier-ranking.jsonl.gz';outside={r['model']:r for r in gzrows(outside_path)}
        source_cfg=collections.defaultdict(dict)
        for i,l,p in c.execute('select id,language,payload from ipm_source'):source_cfg[l][i]=json.loads(p)['lock']
        spell={}
        for l,w,p in f.execute('select language,word,payload from spelling'):spell[l,w]=json.loads(p)['F_spelling_bound'][1]
        totals=collections.Counter();langs=collections.defaultdict(collections.Counter)
        for mid,fam,l,p in c.execute('select id,family,language,payload from model order by id').fetchall():
            m=json.loads(p);cand=[]
            for lex,g in sorted(groups[mid].items()):
                lo,hi,typed=profiles[lex];cand.append(dict(lexeme=lex,word=g[0][2],F=[lo,hi],exact_lexeme_frequency=typed,scopes=[x[0] for x in g],senses=[x[1] for x in g]))
            proof=select(mid,[dict(scope=x['lexeme'],lexeme=x['lexeme'],model=mid,F=x['F'],confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=x['exact_lexeme_frequency'],excluded=False) for x in cand],True)
            floor=max((x['F'][0] for x in cand if x['exact_lexeme_frequency']),default=0);op=[];bounded=[]
            for i,r in sorted(pools[fam,l].items()):
                hi=min(profiles[r['lexeme']][1],r.get('F_upper',100));(bounded if hi<floor else op).append(i)
            oo=[];ob=[];oe=[]
            for x in outside.get(mid,{}).get('observed_outside_candidates',[]):
                if x['every_observed_reading_is_excluded_from_this_model_only'] or x['every_observed_reading_is_grammatical_or_owner_excluded']:oe.append(x['key']);continue
                hi=min(x['highest_observed_ceiling'],max((spell.get((l,z['word']),100) for z in x['observations']),default=100));(ob if hi<floor else oo).append(x['key'])
            po=[]
            for k in ('archive_open','newer_open','outside_open'):
                for r in (m.get('prior_frontier') or {}).get(k,[]):
                    if r.get('scope') not in resolved and r.get('upper_F',100)>=floor:po.append(r)
            winner=proof['representative_lexeme'];finite=winner if not op else None;captured=finite if not oo and not po and mid in outside else None
            rep=None;conditional=None
            if winner:
                x=next(x for x in cand if x['lexeme']==winner);r=json.loads(c.execute('select payload from membership where id=?',(x['scopes'][0],)).fetchone()[0]);rep=dict(lexeme=winner,scope=x['scopes'][0] if len(x['scopes'])==1 else None,sense=x['senses'][0] if len(x['senses'])==1 else None,word=x['word'],F=x['F'],first_component=r['documented_first_component'],supporting_scopes=x['scopes'])
            elif len(cand)==1:conditional=cand[0]
            old=src.execute('select payload from model where id=?',(mid,)).fetchone();prior=json.loads(old[0]) if old else {};before=(prior.get('frequency_replay_rank') or {}).get('documented_winner')
            rank=dict(model=mid,family=fam,language=l,documented_proof=proof,documented_winner=winner,admitted_finite_winner=finite,captured_finite_winner=captured,F_floor=floor,admitted_open=op,admitted_bounded=bounded,outside_open=oo,outside_bounded=ob,outside_excluded=oe,previous_open=po,global_certified=False)
            m.update(candidates=cand,proof=proof,working_representative=rep,conditional_representative=conditional,frequency_replay_rank=rank,unassigned_intake_competitors=[x for x in m.get('unassigned_intake_competitors',[]) if x['scope'] not in resolved],status='selected_documented_subpool_pending_full_frontier' if rep else 'sole_documented_lexeme_frequency_unconfirmed' if conditional else 'unresolved_documented_frequency_or_membership',frontier_replay_required=True)
            c.execute('update model set payload=? where id=?',(canon(m),mid));rows.append(rank)
            d=collections.Counter(models=1,active_models=bool(cand),working=bool(winner),conditional=bool(conditional),admitted_finite=bool(finite),captured_finite=bool(captured),new_working=bool(winner and winner!=before),withdrawn_working=bool(before and before!=winner),bounded_comparisons=len(bounded));totals.update(d);langs[l].update(d)
        c.commit()
        if c.execute('pragma integrity_check').fetchall()!=[('ok',)] or c.execute('pragma foreign_key_check').fetchall():raise ValueError('integrity')
        for table in ('residual','intake_identity','archive_group','ipm_source','ipm_spelling','ipm_lexeme','ipm_lexeme_source'):
            import itertools
            q='select * from '+table+' order by '+','.join(str(k+1) for k in range(len(c.execute('pragma table_info('+table+')').fetchall())))
            sentinel=object()
            if not all(x==y for x,y in itertools.zip_longest(src.execute(q),c.execute(q),fillvalue=sentinel)):raise ValueError('frozen table changed '+table)
        assert len(bound)==len(already)+len(new)
        for table,key in [('membership','id'),('binding','membership_id'),('lexical_identity','id')]:
            for row in src.execute('select * from '+table):
                assert c.execute('select * from '+table+' where '+key+'=?',(row[0],)).fetchone()==row,(table,row[0])
        assert c.execute('select count(*) from owner_model_resolution').fetchone()==(39,)
        assert c.execute('select count(*) from owner_model_resolution where canonical_binding is not null').fetchone()==(38,)
        c.close();src.close();b.close();f.close()
        tmp=Path(tmp);write(tmp/'route-delta.jsonl.gz',[new[k] for k in sorted(new)]);write(tmp/'model-rank.jsonl.gz',rows);write(tmp/'remaining-model-scopes.jsonl.gz',[r for k in sorted(pools) for _,r in sorted(pools[k].items())])
        receipt=dict(schema='stage643-owner-model-review/1',latin_source_sha256=LATIN_SHA,owner_reviewed=39,owner_confirmed=len(new)+len(aliases),owner_aliases=len(aliases),owner_reviewed_conflicts=len(conflicts),source_locks=LOCKS,graph_delta_sha256=digest(a.delta),input_index_sha256=INDEX_SHA,base_sha256=BASE_SHA,frequency_sha256=FREQUENCY_SHA,source_commit='ae34dae7e30d755ac858f8952bb3d6f3e7d0b910',outside_sha256=digest(outside_path),new_bindings=len(new),new_lexemes=len({r['lexeme'] for r in new.values()}),affected_models=len({r['documented_model'] for r in new.values()}),bindings=len(bound),remaining_admitted=sum(r['authority'] not in ('owner_model_pending','owner_model_reviewed_conflict') for p in pools.values() for r in p.values()),remaining_ordinary_admitted=sum(i not in protected and r['authority'] not in ('owner_model_pending','owner_model_reviewed_conflict') for p in pools.values() for i,r in p.items()),special_residuals=sum(i in protected for p in pools.values() for i in p),remaining_owner=sum(r['authority']=='owner_model_pending' for p in pools.values() for r in p.values()),screen=dict(stats),totals=dict(totals),languages={k:dict(v) for k,v in sorted(langs.items())},global_certified=0,membership_changes=0,protected_changes=0,production_changed=False,output_hashes={p.name:digest(p) for p in sorted(tmp.iterdir())})
        (tmp/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n');os.rename(tmp,a.out);print(json.dumps(receipt,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','base','frequency','work','delta','queue','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
