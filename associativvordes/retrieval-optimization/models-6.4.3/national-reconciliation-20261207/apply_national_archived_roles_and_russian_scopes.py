#!/usr/bin/env python3
"""Replay exact archived German comparison corrections and the final literal RU cohort."""
import argparse,collections,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from apply_indexed_national_morphology_clusters import read_url,same_content
from apply_national_historical_scope_repair import ARCH,KEY,RANKS
from build_russian_exact_scoped_roles import build
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon,digest,require
from attach_v12_documentary_evidence import sha

BASE={'less':'e6e7a77ab4fa372916d92c82278229e808a0e4b9bd82f62462be8e495856e729',
      'cond':'0bde7d0859f0affea62652910a6b502527ee3638ab3b95c39dc11ea14cd7f64d'}
TABLE='stage643_v29_russian_scoped_literal_evidence'
RANK='stage643_v29_documented_exact_archived_comparison_reassignment'
GERMAN=('de-v28-archive-wrong-model-rank-locks.jsonl','c04d83df9d33f75e57da9d3810e6204e033a5856b75e9cc25a200c795f6dc582')
POSITIVE=('de-v28-takt-archival-positive-rank-role.jsonl','dfde0ce0e5006210880ce7d2c73922c6decf4917c5cb930de1210984858a43cc')
RUS=('ru-exact-target-roles.jsonl','8c999638dbd9b2e55061e038c5418ef8ab62277c68fe8096d4f5a4173a3932f3')
SOURCES={
 'https://www.duden.de/rechtschreibung/Statue':('42432a5a7efc6905d7a7d58ac2a5936d7f1ec029209e4faaf8bdcd8cae6041db',('Standbild','statua','statuere')),
 'https://www.duden.de/rechtschreibung/statuieren':('e6d2734f1f609ec058106540b618d29329789846f0d3ec6a90350cba4d5f9967',('statuere',)),
 'https://www.duden.de/rechtschreibung/Takt_Rhythmus':('3304f789cc54c01e11ef5ce7920262d94994205a92b90e44fe659c650f95498c',('Feingefühl','französisch tact','tactus')),
 'https://www.dictionnaire-academie.fr/article/A9T0080':('7cc8bab3a3e17d17edf54d916208623282545d33482181dd0bd5fe80eb7ff439',('tactus','tangere')),
 'https://www.uni-kiel.de/anorg/lagaly/group/klausSchiver/ludwig.pdf#page=31':('3b844d66b888138c202f47cfd50965666da188ed325e12a7c460c996cdfd8364',('Vivisektion','vivus','sectio')),
 'https://www.duden.de/rechtschreibung/Vivisektion':('2f1ef82d728df25b267d91903ded7e99ca36d532bb6afbf29cb3687c734fe1a7',('lebenden','Tieren')),
}
TRUE='stage643:model:tag:de:latin-pivot:tactus'; TAKT='et11:membership:11448'

def add_takt(db,q,lane):
    t,m,scope=q['rank_table'],q['model'],q['scope']
    require(q['lane']==lane and t in RANKS and m==TRUE and scope==TAKT and q['archive_sha256']==ARCH and
            q['sense']=='et11:sense:11448' and q['independent_admission_needed'] and not q['changed_normative_membership'] and not q['sense_IPM_certified'],
            'positive historical role extends beyond exact archival comparison')
    for tab,key in [('membership','id'),('intake_identity','id'),('residual','id'),('direct_model_review','scope'),('stage643_owner_scope_reapplication','id')]:
        require(not db.execute('select 1 from '+tab+' where '+key+'=?',(scope,)).fetchone(),'target has active or protected scope in '+tab)
    f=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(q['lexeme'],)).fetchone()
    require(f and list(f[:2])==q['F_range'] and sha(f[2].encode())==q['frequency_source_payload_sha256']
            and not json.loads(f[2])['sense_IPM_certified'],'unproven sense IPM point or spelling bound')
    mp=db.execute('select payload from model where id=?',(m,)).fetchone()[0]
    require(sha(mp.encode())==q['existing_model_sha256'],'not the same current validated model')
    b=q['native_existing_binding']
    mod,ss,mp=db.execute('''select b.model_id,m.sense_id,m.payload from binding b join membership m
                            on b.membership_id=m.id where m.id=?''',(b['scope'],)).fetchone()
    require((mod,ss,sha(mp.encode()),json.loads(mp)['documented_first_component'])==
            (m,b['sense'],b['payload_sha256'],b['first_element']) and b['first_element']=='-tus',
            'active exact tactus witness changed')
    rp=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
    pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
    r,p=map(json.loads,(rp,pp))
    require(sha(rp.encode())==q['rank_sha256'] and sha(pp.encode())==q['pool_sha256'] and not p['recorded_competitors'] and
            not r['open_prior_competitors'] and r[KEY]==q['representative_strict_before'] and q['representative_strict_after'] is None,
            'exact destination pool changed')
    # Preserve the admitted-only F interval in r; the broader envelope is an
    # audited rank-only comparison bound, not a normative F/A/P substitution.
    require(q['new_pool_candidate']==['prior:archive_open',scope,f[1],f[1]] and q['new_rank_candidate']==['archive_open',scope,f[1]] and
            q['comparison_only_finite_F_after']==[r['frequency_bounds'][0],max(r['frequency_bounds'][1],f[1])],
            'candidate or conditional envelope not reproduced')
    p['recorded_competitors'].append(q['new_pool_candidate']);r['open_prior_competitors'].append(q['new_rank_candidate'])
    return r,p,q

def ranks(db,clips,positive,lane,arch,src):
    originals={}
    with zipfile.ZipFile(arch) as ar:
        for t in ('lexemes','senses','memberships'):
            s=ar.read('database/'+t+'.jsonl')
            originals[t]=(sha(s),s.splitlines(keepends=True))
    for u,(pin,words) in SOURCES.items():
        d=read_url(src,u)
        require(d and d[0]==pin and all(same_content(d[1],w) for w in words),'German source changed: '+u)
    out={}
    pos={(e['rank_table'],e['model']):e for e in positive}
    for q in clips:
        t,m=q['rank_table'],q['model'];scope=q['scope']; w=q['word']
        require(t in RANKS and q['comparison_scope_only'] and q['no_membership_or_frequency_mutation'] and
                q['archive_sha256']==ARCH and q['language']=='de' and q['lane']==lane and (t,m) not in out,
                'wrong lane or unsafe archive scope')
        for d in q['archive_identity'].values():
            f,rows=originals[d['table']]; b=rows[d['line']-1]
            require(f==d['file_sha256'] and d['raw_sha256'] in (sha(b),sha(b.rstrip(b'\r\n'))) and json.loads(b)==d['record'],'inexact German archival identity')
        a=q['archive_identity']; require(a['membership']['record']['family_id']==':'.join(('et11','family',m.split(':')[2]))
                       and a['lexeme']['record']['original_spelling']==w and a['membership']['record']['id']==scope,
                       'wrong normative family or historical reading')
        require(not db.execute('select 1 from membership where id=?',(scope,)).fetchone() and
                not db.execute('select 1 from direct_model_review where scope=?',(scope,)).fetchone(),'owner/source archive scope changed')
        rp=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()[0]
        pp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()[0]
        r,p=map(json.loads,(rp,pp))
        old=q['exact_old_pool_row'];rr=q['exact_old_rank_row']
        require(sha(rp.encode())==q['rank_sha256'] and sha(pp.encode())==q['pool_sha256'] and old[:2]==['prior:archive_open',scope] and
                p['recorded_competitors'][q['pool_ordinal']]==old and p['recorded_competitors'].count(old)==1 and
                r['open_prior_competitors'].count(rr)==1 and p['representative_F_lower']==q['representative_F_lower'],
                'exact old German rank context changed')
        p['recorded_competitors'].remove(old);r['open_prior_competitors'].remove(rr)
        out[t,m]=(r,p,q,'exact_wrong_archived_comparison_removed')
    for (t,m),q in pos.items():
        r,p,proof=add_takt(db,q,lane)
        out[t,m]=(r,p,proof,'exact_true_archived_comparison_routed_to_existing_tactus')
    changed=[]
    for (t,m),(r,p,q,action) in sorted(out.items()):
        f=p['representative_F_lower']
        real=[z for z in p['recorded_competitors'] if f is None or z[3]>=f]
        rep=r['documented_representative']
        status=('documented_intervals_overlap' if not rep else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck']
                else 'recorded_competitor_not_strictly_bounded' if real else 'unique_in_documented_and_current_recorded_pool')
        win=(rep if status=='unique_in_documented_and_current_recorded_pool' else None)
        require(r[KEY]==p['strict_recorded_representative'] and not p['coverage_complete'] and not p['global_certified'] and not r['global_certified'],
                'unplanned certified scope change')
        info=q|dict(action=action,prior_leader=r[KEY],new_leader=win,new_recorded_status=status,
                    after_pool_count=len(p['recorded_competitors']),after_open_count=len(real))
        if r[KEY]!=win:changed.append(dict(rank_table=t,model=m,old=r[KEY],new=win))
        r[KEY]=p['strict_recorded_representative']=win
        r['current_recorded_pool_status']=p['status']=status
        p['unbounded_or_overlapping_recorded_competitors']=real
        out[t,m]=r,p,info,action
    require(len(out)==12 and len(changed)==6,'unexpected rank action or winner difference')
    return out,changed

def replay(home,lane,out,latin):
    h=home/'national'; p=h/'live-v28'/f'{lane}.sqlite'; s=h/'v29-proof'; arch=home/'et11.zip'
    require(not out.exists() and digest(p)==BASE[lane] and digest(arch)==ARCH,'base or archive changed')
    def inp(v):
        a=s/v[0];require(digest(a)==v[1],'proof packet baseline changed');return a
    with tempfile.TemporaryDirectory() as ss:
        target=Path(ss)/'ru.jsonl'
        build(home,latin,target)
        require(digest(target)==RUS[1] and digest(inp(RUS))==RUS[1],'Russian proof repeat differs')
    ru=[q for q in load(inp(RUS)) if q['lane']==lane]
    de=[q for q in load(inp(GERMAN)) if q['lane']==lane]
    po=[q for q in load(inp(POSITIVE)) if q['lane']==lane]
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:
        mods,actions=ranks(db,de,po,lane,arch,s/'de-raw')
        rr={}
        for q in ru:
            m=q['model']; p0=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()[0]
            require(sha(p0.encode())==q['pool_sha256'] and json.loads(p0)['recorded_competitors'][q['rank_ordinal']]==q['rank_context']
                    and not q['membership_admitted'] and q['language']=='ru','comparison payload drift')
            key=m,q['rank_ordinal'],q['source']['line'],q['source']['slot']
            require(key not in rr,'duplicated Russian proof')
            rr[key]=q
    require(len(rr)==16,'unexpected Russian evidence census')
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(model text,ordinal int,source_line int,sense_slot int,payload text not null,primary key (model,ordinal,source_line,sense_slot)) without rowid')
            db.execute('create table '+RANK+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
            db.executemany('insert into '+TABLE+' values(?,?,?,?,?)',[(*k,canon(rr[k])) for k in sorted(rr)])
            for (t,m),(r,st,proof,_act) in sorted(mods.items()):
                db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(st),t,m))
                db.execute('insert into '+RANK+' values(?,?,?)',(t,m,canon(proof)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),ru_proof_rows=len(rr),
        archived_rank_links_removed=len(de),archived_rank_links_added=len(po),leader_changes=actions,
        no_source_IPM_or_membership_change=True,development_partition_unchanged=True,global_certifications=0)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('root','out','latin'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True)
    a=p.parse_args();replay(a.root,a.lane,a.out,a.latin)
