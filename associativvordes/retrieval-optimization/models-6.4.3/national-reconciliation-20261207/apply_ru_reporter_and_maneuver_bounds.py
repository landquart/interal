#!/usr/bin/env python3
"""Replay exact tagged headed bounds; do not allocate frequencies to senses."""
import argparse, json, lzma, math, os, shutil, sqlite3, tempfile, unicodedata
from decimal import Decimal
from pathlib import Path
from apply_ru_importer_frequency_upper import RAW, TABS, KEY, recalc, meet
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require
BASE={'less':'3cf59559cba0e716964b9fcb9044cce05d20e8a03db99ea08ce316e6dab55a74',
      'cond':'ccac61008187cbf363d94e9e33423d46d928d7dd0a3e07d7daf0db8ecb7c9acc'}
PIN='3e9deca9f371942977f3fb8dfe86a7ed1f645c1843a99be622e312dea7482c92'
STAGE='stage643_v20_scoped_russian_tagged_bound'
MANU='stage643:model:manu:ru:latin-pivot:manuopera'
REF='манёвренный\tadj'
def norm(s):return unicodedata.normalize('NFC',s).casefold().replace('ё','е').replace('\u00ad','')
def add_one(v,raw,floor):
    n=v*10**12
    return (n//raw if floor else (n+raw-1)//raw)/10**6
def verify(cases,approved,rawdir):
    cap={}
    for sid,seed in sorted(cases['репортёр']['frequency_evidence'].items()):
        stem=Path(sid).name.split('-',1)[0].split('.',1)[0]
        rf=rawdir/(stem+'.tsv.xz');af=approved/sid
        require(digest(rf)==seed['raw_sha256'] and digest(af)==seed['approved_sha256'],'frequency source lock drift')
        denom=seed['normalizing_denominator']; approved_rows=json.loads(af.read_bytes())
        allraw={norm(w):[] for w in cases}
        with lzma.open(rf,'rt',encoding='utf-8') as fd:
            for n,line in enumerate(fd,1):
                row,c,*_=line.rstrip('\r\n').split('\t'); spelling,sep,tag=row.rpartition('_');k=norm(spelling)
                if k in allraw:allraw[k].append([n,spelling,tag,int(c)])
        require(n==(55425 if stem=='rnc' else 493246),'truncated original tagged corpus frequency export')
        for w,c in cases.items():
            q=c['frequency_evidence'][sid]
            expected=q['raw_rows_in_complete_normalization_scan']; norm_rows=allraw[norm(w)]
            require(norm_rows==expected and q['raw_sha256']==seed['raw_sha256'] and q['approved_sha256']==seed['approved_sha256'],
                    'exact normalized contributor envelope differs')
            eligible=q['eligible_exact_alias_tag']
            require(eligible==expected and q['normalizing_denominator']==denom,'unproved source contribution')
            count=sum(z[3] for z in eligible)
            require(round(count*1e6/denom,6)==q['approved_ipm'] and
                    approved_rows[q['approved_rank']]=={c['spelling_alias']:q['approved_ipm']},'approved corpus total mismatch')
            prior,new=q['prior_IPM'],q['new_IPM']
            if w=='репортёр':
                require(c['typed_pos']=='noun' and all(z[2] in ('s','n') for z in eligible) and
                        new==[max(prior[0],add_one(count,denom,True)),prior[1]],
                        'not a supported lower-only interval')
            elif w=='манёвренный':
                require(not c['admitted_scopes'] and c['lexeme'] is None,'unapproved external admission')
                cap[sid]=dict(IPM=[0,add_one(count,denom,False)],approved_rank=q['approved_rank'],approved_IPM=q['approved_ipm'],
                              raw_row=eligible,approved_sha256=seed['approved_sha256'],raw_sha256=seed['raw_sha256'],denominator=denom)
            else:
                require(w=='манёвр' and new[0]==prior[0]==0 and q['direction']=='upper_only_no_lower_due_excluded_same_lemma','excluded meaning cannot supply lower')
                cap_value=add_one(count,denom,False)
                old_upper=q['prior_IPM'][1]
                # Preserve existing approved upper on the conditional projection.
                # On a newly bounded projection round outward, not to the nearest IPM.
                q['new_IPM']=[0,min(x for x in (old_upper,cap_value) if x is not None)]
    return cap
def almost(x,y):return all(abs(a-b)<1e-10 for a,b in zip(x,y,strict=True))
def apply(db,cases,ext,lane,cap,original):
    sourcecfg={s:json.loads(p)['lock'] for s,p in db.execute("select id,payload from ipm_source where language='ru'")}
    linked={}; changed={}; source_changes=0
    for w,c in sorted(cases.items()):
        if w=='манёвренный':continue
        i=c['lexeme']; found=[s for s,wd in db.execute("select id,word from lexical_identity where language='ru'") if norm(wd)==norm(w)]
        require(found==[i] or (w=='манёвр' and set(found)=={i,'et11:lexeme:12878'}),'different admitted folded lexical identity')
        if w=='манёвр':
            require(not db.execute("select 1 from binding where membership_id='et11:membership:12878'").fetchone(),'explicitly excluded military meaning reactivated')
        wanted={x['scope']:x for x in c['admitted_scopes']}
        for s,sense,model,p in db.execute('select m.id,m.sense_id,b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(i,)):
            q=wanted.pop(s);require(q['sense']==sense and q['model']==model and
                                    __import__('hashlib').sha256(p.encode()).hexdigest()==q['payload_sha256'],'existing exact scope changes')
            linked.setdefault(model,set()).add(i)
        require(not wanted,'unbound exact member')
        lo,hi,p=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone()
        fp,=db.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()
        a,b=json.loads(p),json.loads(fp)
        require(a['IPM']==b['IPM'] and almost([lo,hi],c['F_before']),'old head interval not exact')
        ipm=a['IPM'].copy();proofs=[]
        for sid,q in sorted(c['frequency_evidence'].items()):
            new=q['new_IPM'];old=q['prior_IPM'];require(ipm[sid]==old,'prior source interval differs')
            if new==old:continue
            state='original_tagged_head_'+q['direction']+'_not_point'
            env=dict(scope=i,source=sid,word=w,evidence_id='ru-v17-identity-replay:'+i+':'+sid,IPM=new,
                     proof=q,sense_IPM_certified=False,lexical_point=False)
            last=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
            require(list(last[:2])==old and last[2] is None,'prior source row changes or would replace point')
            e=json.loads(last[-1]);e['proofs'].append(env)
            db.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*new,state,canon(e),i,sid))
            db.execute('update stage643_membership_ipm set ipm_lower=?,ipm_upper=?,state=? where lexeme_id=? and source_id=?',(*new,state,i,sid))
            ipm[sid]=new;proofs.append(env); source_changes+=1
        if not proofs:continue
        src,cats=recalc({s:sourcecfg[s] for s in ipm},ipm);F=meet(src,[lo,hi])
        for _,v in b.get('legacy_F_constraints',[]):F=meet(F,v)
        require((almost(F,c['F_after']) or (w=='манёвр' and abs(F[1]-c['F_after'][1])<1e-5)) and F!=[lo,hi],'unexpected scoped frequency')
        for tree in (a,b):
            tree.update(F=F,IPM=ipm,source_F=src,categories=cats)
            tree.setdefault('source_evidence',[]).extend(proofs)
        db.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*F,canon(a),i))
        db.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(b),i))
        db.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*F,i))
        db.execute('update direct_preferred_model set F_lower=?,F_upper=? where lexeme_id=?',(*F,i))
        db.execute('insert into '+STAGE+' values(?,?)',(i,canon(dict(old=[lo,hi],new=F,proofs=proofs))))
        changed[i]=F
    used=dict(original['IPM'])
    for sid,q in cap.items():used[sid]=meet(used[sid],q['IPM'])
    ub=recalc({s:sourcecfg[s] for s in used},used)[0][1]
    require(ub<=original['F_upper']+1e-5,'new upper not at least as narrow within rounding')
    db.execute('insert into '+STAGE+' values(?,?)',('typed:'+REF,canon(dict(IPM=used,original_F_upper=original['F_upper'],
                  source_proofs=cap,new_F_upper=ub,admitted=False))))
    summaries=[]
    for model,ids in sorted(linked.items()):
        if not (ids & changed.keys() or (model==MANU and cap)):continue
        for t in TABS:
            r=json.loads(db.execute('select payload from '+t+' where model=?',(model,)).fetchone()[0])
            p=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()[0])
            require(not (r['global_certified'] or p['global_certified'] or p['coverage_complete']),'global scope invalid')
            for item in r['documented_candidates']:
                if item['lexeme'] in changed:item['F']=changed[item['lexeme']]
            recorded=p['recorded_competitors']
            if model==MANU:
                targets=[z for z in recorded if z[:2]==['external',REF]]
                require(len(targets)==1 and abs(targets[0][-1]-original['F_upper'])<1e-8,'external exact scoped predecessor differs')
                targets[0][-1]=min(targets[0][-1],ub)
            candidates={v['lexeme']:v['F'] for v in r['documented_candidates']}
            floor=max(f[0] for f in candidates.values()); poss=sorted(i for i,f in candidates.items() if f[1]>=floor)
            representative=poss[0] if len(poss)==1 else None
            holds=[v for v in recorded if v[-1]>=floor]
            status=('documented_intervals_overlap' if representative is None else 'coverage_recheck_required' if
                    r['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded'
                    if holds else 'unique_in_documented_and_current_recorded_pool')
            win=representative if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not r[KEY] or r[KEY]==win,'rank regression')
            r.update(documented_representative=representative,possible_documented_representatives=poss,
                     frequency_bounds=[floor,max(f[1] for f in candidates.values())],current_recorded_pool_status=status)
            r[KEY]=win
            p.update(documented_representative=representative,possible_documented_representatives=poss,representative_F_lower=floor if representative else None,
                     unbounded_or_overlapping_recorded_competitors=holds,status=status,strict_recorded_representative=win)
            db.execute('update '+t+' set payload=? where model=?',(canon(r),model))
            db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),model,t))
            summaries.append(dict(table=t,model=model,documented=representative,strict_recorded=win,blocking=len(holds)))
    return dict(lane=lane,changed_lexeme_F=changed,source_intervals_tightened=source_changes,new_source_points=0,no_membership_or_global_change=True,
                maneuverable_typed_upper_bound=ub,rank_recalculation=summaries)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('base','packet','approved-corpora','publisher-raw','external','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args()
    require(digest(a.base)==BASE[a.lane] and digest(a.packet)==PIN and not a.out.exists(),'checkpoint or evidence changed')
    c=json.loads(a.packet.read_bytes())['projections'][a.lane]
    ext=[q for q in load(a.external) if q['language']=='ru' and q['word']=='манёвренный']
    require(len(ext)==1,'normalized whole spelling prior source missing')
    if 'манёвренный' not in c:
        # The conditional lane already had the approved external ceiling and
        # only needs a new context-bound update on an admitted noun.
        c_cond=c
        temp=c.copy();temp['манёвренный']=json.loads(a.packet.read_bytes())['projections']['less']['манёвренный']
        cap=verify(temp,a.approved_corpora,a.publisher_raw)
        c=c_cond
    else:
        cap=verify(c,a.approved_corpora,a.publisher_raw)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+STAGE+'(scope text primary key,payload text not null) without rowid')
            result=apply(db,c,ext,a.lane,cap,ext[0])
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,a.out)
    result.update(input_sha256=BASE[a.lane],output_sha256=digest(a.out),proof_sha256=PIN,original_external_sha256=digest(a.external))
    a.out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
