#!/usr/bin/env python3
"""Replay precisely disproved EN candidate-to-model links; retain all source scopes."""
import argparse, base64, hashlib, itertools, json, os, shutil, sqlite3, tempfile, zipfile
from pathlib import Path
from integrate_national_competitor_evidence import load
from reconcile_national_formation import canon, digest, require
from prune_exact_wrong_archive_model_links import ARCHIVE_SHA

TABS=('stage643_model_rank','stage643_working_rank')
KEY='strict_representative_within_documented_and_recorded_residual_pool'
BASE={'less':'98cf1fc29ebba6b7d5e0c13aa5281a2d1366afac8544bcf21710a3a40013a3fd',
      'cond':'21e86147633f0d1cf4488218a9673d7ea6cf3d8936bd4bb704e8c6890492bf39'}
SCOPES={
 'et11:membership:12987':('pantry','et11:family:pan','internal','noun', {'panetto','panino','panada','ad','con'}),
 'et11:membership:3655':('indict','et11:family:dic','internal','verb', {'verdit','dictio','iudex','contra','de','prae','bene'}),
 'et11:membership:10897':('sonar','et11:family:son','prior:archive_open','noun',{'sonare'}),
 'et11:membership:840':('nonsense','et11:family:sent','prior:archive_open','noun',{'dis'}),
}
SNAPS={
 'ahd-pantry.html':'acab58a833622ba2b74587f1a9aa201ec58080cff323c813aa79eef2292e98bd',
 'ahd-indict.html':'e5595f84b3b62e0fa28073ea931937a7d991b340683bcaf2444235b88e638b20',
 'ahd-indite.html':'452682c7e92a25f5b84c31dd3427539fb196fee03a5f6b4742ac1363108caf81',
 'noaa-sonar.html':'521fd6c0fe87fbf3a42fa87d399dc19fec8701adf0c1e16d903c920cd908404f',
}
PIN='420b298e5d83e949e8abb74fdd8731798dc6d17baa7f1145b1748a5da4f5948f'
CACHE='c01bad09b1abb91fcaf065cef9355fdc0d3187fa9471cbac8e23cf55a289d0ac'
def sha0(s):return hashlib.sha256(s.encode()).hexdigest()

def validate_inputs(packet,archive,html,cache):
    require(digest(packet)==PIN and digest(archive)==ARCHIVE_SHA and digest(cache)==CACHE,'pinned source changed')
    for f,h in SNAPS.items():
        require(digest(html/f)==h,'specialist archived page changed')
    allproof=list(load(packet))
    require({r['scope'] for r in allproof}==set(SCOPES),'proof contexts differ')
    with zipfile.ZipFile(archive) as z:
        lock=json.loads(z.read('database/SHA256SUMS.json'))
        for t,k in [('membership','memberships.jsonl'),('sense','senses.jsonl'),('lexeme','lexemes.jsonl')]:
            data=z.read('database/'+k); require(hashlib.sha256(data).hexdigest()==lock[k],'archive member lock')
            lines=data.splitlines(keepends=True)
            for x in allproof:
                q=x['exact_archival_identity'][t]; b=lines[q['line']-1]
                require(q['record']==json.loads(b) and hashlib.sha256(b).hexdigest()==q['raw_sha256']
                        and lock[k]==q['file_sha256'],'exact ET11 scope')
    need={x['word']:x for x in allproof if x['frozen_dictionary_sources']}
    found=set()
    for c in load(cache):
        for word,r in need.items():
            for e in r['frozen_dictionary_sources']:
                if e['line']!=c['line']:continue
                raw=base64.b64decode(c['raw_base64'],validate=True)
                j=json.loads(raw)
                require(e['raw_sha256']==c['raw_sha256']==hashlib.sha256(raw).hexdigest()
                        and j['word']==word and j['pos']=='noun','primary frozen head drift')
                found.add((word,e['line']))
    require(found=={(word,e['line']) for word,r in need.items() for e in r['frozen_dictionary_sources']},
            'some original dictionary heads not in locked cache')
    return allproof

def change_plan(db,original,proof,lane):
    out=[]
    for e in proof:
        scope=e['scope']; w,fam,kind,pos,models=SCOPES[scope]
        j=e['exact_archival_identity']
        require(e['word']==w and e['family']==fam and j['membership']['record']['family_id']==fam and
                j['membership']['record']['sense_id']==j['sense']['record']['id'] and
                j['membership']['record']['lexeme_id']==j['lexeme']['record']['id'] and
                (j['lexeme']['record']['original_spelling'],j['lexeme']['record']['pos'])==(w,pos),'archive scope join')
        require(not db.execute('select 1 from binding where membership_id=?',(scope,)).fetchone(),'scope unexpectedly active')
        if kind=='internal':
            p=json.loads(db.execute('select payload from direct_model_review where scope=?',(scope,)).fetchone()[0])
            require(p['protected'] and p['word']==w and p['sense']==j['sense']['record']['id'],'exact protected relation missing')
        for x in e['exact_wrong_scope_edges'][lane]:
            model,t=x['model'],x['rank_table']
            require(t in TABS and model.rsplit(':',1)[-1] in models,'unproven wrong model')
            oldpool=original.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()[0]
            historic=json.loads(oldpool)
            require(sha0(oldpool)==x['pool_sha256'] and historic['recorded_competitors'][x['ordinal']]==x['exact_row'] and
                    x['exact_row'][:2]==[kind,scope],'recorded source ordinal drift')
            p=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(model,t)).fetchone()[0])
            r=json.loads(db.execute('select payload from '+t+' where model=?',(model,)).fetchone()[0])
            require((r['family'],r['language'])==(fam,'en') and p['recorded_competitors'].count(x['exact_row'])==1,
                    'current exact scope competition unavailable')
            field='open_internal_competitors' if kind=='internal' else 'open_prior_competitors'
            part=[scope,x['exact_row'][2]] if kind=='internal' else ['archive_open',scope,x['exact_row'][2]]
            require(r[field].count(part)==1,'current exact rank scope unavailable')
            updated=[leg for leg in p['recorded_competitors'] if leg!=x['exact_row']]
            w0=r['documented_representative']; pvs=r['possible_documented_representatives']
            floor=next((x['F'][0] for x in r['documented_candidates'] if x['lexeme']==w0),
                       max((x['F'][0] for x in r['documented_candidates']),default=0))
            holds=[k for k in updated if k[-1]>=floor]
            status=('no_confirmed_candidate' if not pvs else 'documented_intervals_overlap' if not w0 else
                    'coverage_recheck_required' if r['new_or_changed_model_competitor_coverage_requires_recheck'] else
                    'recorded_competitor_not_strictly_bounded' if holds else
                    'unique_in_documented_and_current_recorded_pool')
            win=w0 if status=='unique_in_documented_and_current_recorded_pool' else None
            require(not r[KEY] or r[KEY]==win,'strict lead must not regress')
            newp=p|{'recorded_competitors':updated,'unbounded_or_overlapping_recorded_competitors':holds,
                    'strict_recorded_representative':win,'status':status}
            newr=r|{field:[z for z in r[field] if z!=part],KEY:win,'current_recorded_pool_status':status}
            require(not newp['global_certified'] and not newp['coverage_complete'],'no global claims')
            out.append((t,model,scope,x['exact_row'],newr,newp,p['status']))
    require(len(out)==28 and len({(a,b) for a,b,*_ in out})==28,'wrong exact model set')
    return sorted(out)

def run(index,baseline,edited,proof,lane):
    require(digest(index)==BASE[lane] and not edited.exists(),'rank checkpoint changed')
    edited.parent.mkdir(parents=True,exist_ok=True)
    with sqlite3.connect(index.resolve().as_uri()+'?mode=ro',uri=True) as db, sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro',uri=True) as orig:
        rows=change_plan(db,orig,proof,lane)
    with tempfile.TemporaryDirectory(dir=edited.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'
        shutil.copyfile(index,dst)
        with sqlite3.connect(dst) as db:
            db.execute('begin immediate')
            db.execute('create table stage643_v8_exact_scope_rank_pruning(rank_table text,model text,scope text,payload text not null,primary key(rank_table,model,scope)) without rowid')
            for (t,m,s,old,a,b,pst) in rows:
                db.execute('update '+t+' set payload=? where model=?',(canon(a),m))
                db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(b),t,m))
                db.execute('insert into stage643_v8_exact_scope_rank_pruning values(?,?,?,?)',
                           (t,m,s,canon(dict(previous_exact_edge=old,new_status=b['status'],old_status=pst))))
            db.commit()
            require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        os.replace(dst,edited)
    return dict(input_sha256=BASE[lane],output_sha256=digest(edited),lane=lane,changed_rank_rows=len(rows),
                new_recorded_representatives=[dict(rank=t,model=m,scope=s,lexeme=b['strict_recorded_representative'])
                    for t,m,s,_,a,b,pst in rows if b['strict_recorded_representative'] and b['status']!=pst],
                membership_changes=0,frequency_changes=0,global_changes=0,original_lexical_and_archive_proofs_untouched=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--lane',choices=['less','cond'])
    a=p.parse_args();h=a.root
    f=h/'national/first-cycle/reviewed-english-exact-archival-wrong-model-edges.jsonl'
    proof=validate_inputs(f,h/'et11.zip',h/'national/priority-dossiers',h/'national/sealed-source-cache/en-physical-rows.jsonl.gz')
    for l in ([a.lane] if a.lane else ['less','cond']):
        index=h/'national'/'live-v7'/l/'1.sqlite'
        result=run(index,h/'current'/l/'index.sqlite',a.out/f'{l}.sqlite',proof,l)
        (a.out/f'{l}.json').write_text(canon(result)+'\n')
        print(canon(result))
