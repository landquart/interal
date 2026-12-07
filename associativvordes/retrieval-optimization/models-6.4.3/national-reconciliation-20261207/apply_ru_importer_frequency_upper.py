#!/usr/bin/env python3
"""Narrow one identity-safe admitted Russian competitor conservatively."""
import argparse, json, lzma, os, shutil, sqlite3, tempfile, unicodedata, zipfile
from pathlib import Path
from reconcile_national_formation import canon, digest, require
from full_scan import recalc, meet

INPUT='69559d398a68b7b89868e2c1a5567c227703154c7c28969973002888b2f9e1d7'
PROOFS={
 'импортёр':('9f7f952bec0e653c1078c38ece0fb0f08d66789c6c38d578419de73958961d5c','stage643:model:port:ru:prefix:direction:in','et11:lexeme:9316'),
 'экспортёр':('063df986d3e95da1483ca16c1af5a56c3ea11c91627a692c0a8cad6d6ae58c8f','stage643:model:port:ru:prefix:out:ex','et11:lexeme:9317'),
 'курьёзный':('c36aa8eb09998c19a78795c0766e1fc81d9dd93140091c68acc661f1c07c9bf1','stage643:model:cur:ru:latin-pivot:curiosus','et11:lexeme:3394')}
ET11='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
KEY='strict_representative_within_documented_and_recorded_residual_pool'
TABS=('stage643_model_rank','stage643_working_rank')
RAW={'s':'rnc.tsv.xz','n':'ruwac.tsv.xz'}
TABLE='stage643_v16_exact_source_frequency_cap'
def norm(w):return unicodedata.normalize('NFC',w).casefold().replace('ё','е')
def approve(cases,files,rawdir,archive):
    require(digest(archive)==ET11,'ET11 archive pin')
    with zipfile.ZipFile(archive) as z:
        native={}
        for line in z.read('database/lexemes.jsonl').splitlines():
            j=json.loads(line)
            if j['id'] in {a['lexeme'] for a in cases.values()}:native[j['id']]=j
        for word,c in cases.items():
            n=native[c['lexeme']]
            require((n['language'],n['original_spelling'],n['pos'])==('ru',word,'adj' if word=='курьёзный' else 'noun'),'archive POS scope changed')
    for sid,seed in sorted(cases['импортёр']['observations'].items()):
        path=files/sid
        require(digest(path)==seed['approved_sha256'],'approved reference changed')
        original=seed['original_row'];tag=original[2];full=rawdir/RAW[tag]
        require(digest(full)==seed['original_export_sha256'],'publisher export changed')
        total=0; found={norm(w):[] for w in cases}
        with lzma.open(full,'rt',encoding='utf-8') as read:
            for n,line in enumerate(read,1):
                total+=1
                head,rawcount,*_=line.rstrip('\r\n').split('\t')
                w,_,t=head.rpartition('_');k=norm(w)
                if k in found: found[k].append([n,w,t,int(rawcount)])
        approved=json.loads(path.read_bytes())
        for word,case in cases.items():
            q=case['observations'][sid];original=q['original_row']
            require(total==q['original_complete_scan_rows'] and found[norm(word)]==[original] and
                    q['denominator']==seed['denominator'] and q['original_export_sha256']==seed['original_export_sha256'],
                    'full tagged lexical bucket not exact')
            upper=(original[3]*10**12+q['denominator']-1)//q['denominator']/10**6
            hit=approved[q['approved_rank']]
            require(hit=={original[1]:q['approved_ipm']} and upper==q['conservative_new_IPM'][1],
                    'source rounding or exact spelling changed')

def change(db,case,word):
    _,MODEL,WIN=PROOFS[word]
    s,i=case['scope'],case['lexeme']
    rel=db.execute("""select m.sense_id,m.family,m.language,i.word,b.model_id
      from membership m join lexical_identity i on m.lexeme_id=i.id
      join binding b on m.id=b.membership_id where m.id=? and m.lexeme_id=?""",(s,i)).fetchone()
    require(tuple(rel)==(case['sense'],case['family'],'ru',word,MODEL),'wrong admitted exact scope')
    require(db.execute('select count(*) from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(i,)).fetchone()[0]==1,'unexpected other model scopes')
    for lex,form in db.execute("select id,word from lexical_identity where language='ru'"):
        if norm(word)==norm(form):require(lex==i,'different normalized lexical identity')
    lo,hi,p=db.execute('select F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone()
    lex=json.loads(p)
    pos=db.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()
    f=json.loads(pos[0])
    require(f['IPM']==lex['IPM'] and f['F']==lex['F']==[lo,hi]==case['prior_candidate']['F'],'prior frequency differs')
    config={sid:json.loads(q)['lock'] for sid,q in db.execute("select id,payload from ipm_source where language='ru'")}
    conf={k:config[k] for k in f['IPM']}
    newproofs=[]
    for sid,q in sorted(case['observations'].items()):
        a,b,point,oldstate,old=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
        require(point is None and oldstate=='unknown_upper' and [a,b]==q['prior_IPM']==f['IPM'][sid] and conf[sid]['sha256']==q['approved_sha256'],'prior IPM gate mismatch')
        new=q['conservative_new_IPM']
        require(new[0]==a and a<=new[1] and (b is None or new[1]<b),'not a conservative strict tightening')
        proof=q|dict(evidence_id=f'exact-ru-alias-source-cap:{s}:{sid}',scope=s,lexeme=i,word=word,
                     language='ru',non_point_upper=True,source=sid,typed_source_frequency_point=False,sense_IPM_certified=False)
        newproofs.append(proof)
        old=json.loads(old)
        old['proofs'].append(proof)
        state='complete_original_tagged_folded_head_upper_bound'
        db.execute('update ipm_lexeme_source set ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(new[1],state,canon(old),i,sid))
        db.execute('update stage643_membership_ipm set ipm_upper=?,state=? where lexeme_id=? and source_id=?',(new[1],state,i,sid))
        f['IPM'][sid]=new
    raw,cats=recalc(conf,f['IPM']); final=meet([lo,hi],raw)
    for _,iv in f.get('legacy_F_constraints',[]):final=meet(final,iv)
    require(lo==final[0] and final[1]<case['prior_incumbent_candidate']['F'][0] and abs(final[1]-case['proposed_candidate_F_upper'])<1e-10,'insufficient strict advantage')
    for q in (lex,f):
        q.update(IPM=f['IPM'],F=final,source_F=raw,categories=cats)
        q.setdefault('source_evidence',[]).extend(newproofs)
    db.execute('update ipm_lexeme set F_upper=?,payload=? where id=?',(final[1],canon(lex),i))
    db.execute('update binding set F_upper=? where membership_id=?',(final[1],s))
    db.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(f),i))
    require(db.execute('select count(*) from direct_preferred_model where lexeme_id=?',(i,)).fetchone()[0]==0,'stale direct model frequency')
    for t in TABS:
        r=json.loads(db.execute('select payload from '+t+' where model=?',(MODEL,)).fetchone()[0])
        p=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(MODEL,t)).fetchone()[0])
        require(r['documented_representative'] is None and not r[KEY] and
                not r['new_or_changed_model_competitor_coverage_requires_recheck'] and
                not p['global_certified'] and not p['coverage_complete'],'existing rank assumptions changed')
        candidates=r['documented_candidates']; idx={v['lexeme']:v for v in candidates}
        require({WIN,i}<=set(idx) and idx[i]==case['prior_candidate'] and idx[WIN]==case['prior_incumbent_candidate'],'ranked model identity drift')
        idx[i]['F']=final
        floor=max(v['F'][0] for v in idx.values())
        possible=sorted(lex for lex,item in idx.items() if item['F'][1]>=floor)
        require(i not in possible and WIN in possible,'failed strict candidate elimination')
        representative=possible[0] if len(possible)==1 else None
        holds=[v for v in p['recorded_competitors'] if v[-1]>=floor]
        status=('documented_intervals_overlap' if representative is None else
                'recorded_competitor_not_strictly_bounded' if holds else
                'unique_in_documented_and_current_recorded_pool')
        winner=representative if representative and not holds else None
        r.update(documented_representative=representative,possible_documented_representatives=possible,
                 frequency_bounds=[floor,max(v['F'][1] for v in idx.values())],current_recorded_pool_status=status)
        r[KEY]=winner
        p.update(documented_representative=representative,possible_documented_representatives=possible,
                 representative_F_lower=floor if representative else None,
                 unbounded_or_overlapping_recorded_competitors=holds,status=status,strict_recorded_representative=winner)
        db.execute('update '+t+' set payload=? where model=?',(canon(r),MODEL))
        db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),MODEL,t))
    db.execute('insert into '+TABLE+' values(?,?)',(s,canon(dict(prior_F=[lo,hi],F=final,scope=s,lexeme=i,model=MODEL,
                                                               source_proofs=newproofs,new_documented_representative=representative,
                                                               no_membership_or_global_change=True))))
    return dict(model=MODEL,scope=s,prior_F=[lo,hi],new_F=final,documented_representative=representative,recorded_pool_leader=winner,
                remaining_rank_competitors=len(holds),updated_source_caps=2,global_certified=False,approved_source_points_added=0)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('base','approved-corpora','publisher-raw','archive','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--packet',type=Path,nargs=len(PROOFS),required=True)
    a=p.parse_args()
    require(digest(a.base)==INPUT and not a.out.exists(),'checkpoint changed')
    cases={}
    for f in a.packet:
        j=json.loads(f.read_bytes());w=j['word']
        require(w in PROOFS and w not in cases and digest(f)==PROOFS[w][0],'exact evidence tampered')
        cases[w]=j['scenario']['less']
    require(cases.keys()==PROOFS.keys(),'missing exact approved scope')
    approve(cases,a.approved_corpora,a.publisher_raw,a.archive)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(a.base,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(scope text primary key,payload text not null) without rowid')
            result={'comparisons': [change(db,case,w) for w,case in sorted(cases.items())]}
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,a.out)
    result.update(input_sha256=INPUT,output_sha256=digest(a.out),proof_sha256={k:v[0] for k,v in PROOFS.items()})
    a.out.with_suffix('.json').write_text(canon(result)+'\n')
    print(canon(result))
