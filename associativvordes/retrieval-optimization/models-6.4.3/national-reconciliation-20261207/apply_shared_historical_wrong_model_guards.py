#!/usr/bin/env python3
"""Use independently pinned historic branches to remove only disproved comparisons."""
import argparse,hashlib,json,os,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from attach_v12_documentary_evidence import Parse
from reconcile_national_formation import canon,digest,require
from prune_exact_wrong_archive_model_links import ARCHIVE_SHA
from apply_remaining_shared_morphology_cohorts import KEY,TABS

BASE={'less':'2c4046da5e55afb2f3471c24c192f8725f99a9cb6219f15c6474e4430970c1df',
      'cond':'4407486d1d7613e069a97034a990c7bc154786b9f53577fa4cc5a6672a5ae662'}
TARGETS={
 '4210':('en','refine','verb','fin',('latin-pivot:finalis',)),
 '4217':('en','refinement','noun','fin',('latin-pivot:finalis',)),
 '4225':('de','Raffinerie','noun','fin',('latin-pivot:finalis',)),
 '12356':('en','valuation','noun','val',('latin-pivot:ualidus','prefix:before:prae')),
}
SOURCES={
 'acad-affiner.html':('https://www.dictionnaire-academie.fr/article/A9A0738','ff93cd80bb54ed3b4523b7326782c696702c8ebc4e449eeff404e932a1e52b60',('Dérivé de l’adjectif','affiner')),
 'acad-fin-adj.html':('https://www.dictionnaire-academie.fr/article/A9F0803','541ef75384d6fe682afcfab98172816c0a95ad37dc3cb137ab429f07e82b7267',('Issu du substantif latin','finis')),
 'acad-raffinerie.html':('https://www.dictionnaire-academie.fr/article/A9R0249','1465c5bce79a781004a9f8840f252f4815ab910da4405f81d4e349a0be0eb51f',('Dérivé de','raffiner')),
 'ahd-refinement.html':('https://www.ahdictionary.com/word/search.html?q=refinement','9d291009fa5fd14f5c568f08fbeae60e8e1e8c076c17238f37b2155624794c35',('refine','refinement')),
 'ahd-value.html':('https://ahdictionary.com/word/search.html?id=V5017000','22929e4c7d1ededbaf002ca18257f54a1b3238abd720dcd61852c2affac46718',('past participle of','valoir')),
 'and-valuer.html':('https://anglo-norman.net/entry/valuer_2','def73ff20edc6701bff94282ec0d153fa744c05c8ab1f724b6b99a8e8ad5af98',('valuer','to estimate, value')),
 'duden-raffinerie.html':('https://www.duden.de/rechtschreibung/Raffinerie','4e73a6863933f49583e1a91281957520fafd8c4c80c8b25c3baadbef6841dd91',('französisch','raffinerie')),
 'oxford-refine.html':('https://www.oxfordlearnersdictionaries.com/definition/english/refine','ea59276a8b1883c21a9b21cf1923660c6c74bdb09f97c9d4e7274b4cd8c46d15',('re-','fine')),
 'tlfi-raffiner.html':('https://www.cnrtl.fr/etymologie/raffiner','d369e636d11fe9baeb089bc8169a5f151a7a3b187334fbf46755f99c744987e4',('affiner','préf.')),
}
TABLE='stage643_v24_explicit_historical_wrong_model_guards'
def sh(s):return hashlib.sha256(s.encode()).hexdigest()
def compare(db,archives):
    notes={}
    for n,(l,w,pos,fam,mods) in TARGETS.items():
        scope='et11:membership:'+n
        x=archives[n]; y=x['membership']; d=x['lexeme']; a=x['sense']
        require((y['id'],y['family_id'],y['sense_id'],y['lexeme_id'])==(scope,'et11:family:'+fam,a['id'],d['id']) and
                (d['language'],d['original_spelling'],d['pos'])==(l,w,pos),'original archive scope drift')
        p=db.execute('select payload from direct_model_review where scope=?',(scope,)).fetchone()[0];q=json.loads(p)
        require(q['protected'] and q['membership_unchanged'] and not q['exclusive_historical_proof']
                and (q['scope'],q['word'],q['sense'])==(scope,w,a['id']),'archive record is not an exact protected alternative')
        require(not db.execute('select 1 from binding where membership_id=?',(scope,)).fetchone(),'scope unexpectedly bound')
        variants=q['retained_model_choices']
        require(all(not any(z and z.endswith(':'+model) for z in variants) for model in mods),'target overlaps a genuine retained branch')
        srcs=([k for k in SOURCES if k not in ('and-valuer.html','ahd-value.html')] if fam=='fin' else ['and-valuer.html','ahd-value.html'])
        why=('The source chains of refining from fine/finis/affiner and the retained finio alternate do not run through finalis. Keep every cited viable alternate.'
             if fam=='fin' else 'Exact worth-estimation readings continue value/valuer through valoir; prae-validus or the adjective validus is not a step in either documented route.')
        for mod in mods:
            mid='stage643:model:'+fam+':'+l+':'+mod
            notes.setdefault(mid,[]).append(dict(word=w,scope=scope,prior_direct_review_hash=sh(p),archive_sense=a,
                            other_historical_alternatives_preserved=variants,sources={SOURCES[k][0]:SOURCES[k][1] for k in srcs},reason=why))
    out=[]
    for mid,ees in sorted(notes.items()):
        scopes={e['scope'] for e in ees}
        for t in TABS:
            oldr=db.execute('select payload from '+t+' where model=?',(mid,)).fetchone()[0]
            oldp=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(mid,t)).fetchone()[0]
            r,p=map(json.loads,(oldr,oldp))
            target=[z for z in p['recorded_competitors'] if z[0]=='internal' and z[1] in scopes]
            require(len(target)==len(scopes) and {z[1] for z in target}==scopes,'historical exact comparison closure mismatch')
            parts=[[z[1],z[2]] for z in target]
            require(all(r['open_internal_competitors'].count(own)==1 for own in parts),'exact internal source scope drift')
            after=[z for z in p['recorded_competitors'] if z not in target]
            floor=p['representative_F_lower']; overlaps=[v for v in after if floor is None or v[-1]>=floor]
            rep=r['documented_representative']
            status=('documented_intervals_overlap' if not rep else 'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else
                    'recorded_competitor_not_strictly_bounded' if overlaps else 'unique_in_documented_and_current_recorded_pool')
            win=rep if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not (r[KEY] and r[KEY]!=win) and not p['coverage_complete'] and not p['global_certified'],'rank cert drift')
            rp=r|{'open_internal_competitors':[x for x in r['open_internal_competitors'] if x not in parts],KEY:win,'current_recorded_pool_status':status}
            pp=p|{'recorded_competitors':after,'unbounded_or_overlapping_recorded_competitors':overlaps,'strict_recorded_representative':win,'status':status}
            out.append((t,mid,rp,pp,dict(proofs=ees,exact_removed_edges=target,prior_pool_sha256=sh(oldp),prior_rank_sha256=sh(oldr),old_status=p['status'],new_status=status,leader_new=win if win!=r[KEY] else None)))
    require(len(out)==8 and sum(len(e['exact_removed_edges']) for *_,e in out)==10,'unexpected amount of changed rank scopes')
    return out

def replay(home,lane,out):
    base=home/'national';p=base/'live-v23'/f'{lane}.sqlite'; archive=home/'et11.zip'
    require(not out.exists() and digest(p)==BASE[lane] and digest(archive)==ARCHIVE_SHA,'input or branch checkpoint drift')
    for f,(_,sha,keys) in SOURCES.items():
        file=base/'v24-proof'/f
        require(digest(file)==sha,'pinned independent dictionary changed')
        d=Parse();d.feed(file.read_text(errors='replace'));t=' '.join(' '.join(d.body).split())
        require(all(k in t for k in keys),'exact dictionary content differs')
    ar={i:{} for i in TARGETS}
    with zipfile.ZipFile(archive) as z:
        for t in ('membership','lexeme','sense'):
            for line in z.read('database/'+t+'s.jsonl').splitlines():
                v=json.loads(line);n=v['id'].rsplit(':',1)[-1]
                if n in ar:ar[n][t]=v
    with sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True) as db:touched=compare(db,ar)
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite';shutil.copyfile(p,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table '+TABLE+'(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
            for t,m,rp,pp,j in touched:
                db.execute('update '+t+' set payload=? where model=?',(canon(rp),m))
                db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(pp),m,t))
                db.execute('insert into '+TABLE+' values(?,?,?)',(t,m,canon(j)))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,out)
    result=dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),exact_rank_rows_modified=len(touched),exact_comparisons_removed=sum(len(e['exact_removed_edges']) for *_,e in touched),
                new_strict_recorded_leaders=[dict(rank=t,model=m,winner=j['leader_new']) for t,m,*_,j in touched if j['leader_new']],
                no_admission_no_frequency_no_global_claim=True,protected_alternatives_preserved=True)
    out.with_suffix('.json').write_text(canon(result)+'\n');print(canon(result))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args()
    replay(a.root,a.lane,a.out)
