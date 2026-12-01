#!/usr/bin/env python3
"""Verify the published 25% source catalog, exact prior decisions, and delta source joins.
Run independently against the preserved raw source bytes. No new normative promotion.
"""
import argparse,collections,concurrent.futures as cf,gzip,hashlib,json,math,os,resource,shutil,sqlite3,sys,time,unicodedata,zipfile
from pathlib import Path
from pipeline import HERE, PINS, count, ro, need, atom, canon, sha, wiki_stream, wiki_job, selected, tc, sj
import owner_decision_overlay as od
import reading_evidence as rev
ST62=HERE.parent/'scaling-stage-6.2';ST61=HERE.parent/'scaling-stage-6.1'
FROZEN='8947e4c85dae4095066614d02023606b751014685c363050fd3521f10e4e685d'
def verify_shards(root,native):
    catalog=root/'experimental-index.sqlite'
    # Make the downloadable catalog self-contained; immutable raw shards stay byte-identical.
    copy=root/'native25/native.sqlite';copy.parent.mkdir(exist_ok=True)
    if not copy.exists():shutil.copyfile(native,copy)
    with sqlite3.connect(catalog) as d:
        for name,path,h,b in d.execute('select * from artifact').fetchall():
            p=copy if name=='native' else root/path
            need(p.is_file() and p.stat().st_size==b and sha(p)==h,'artifact pin '+name)
            if name=='native':d.execute('update artifact set relative_path=? where name=?',(os.path.relpath(copy,root),name))
        need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'catalog integrity')
    return {'native_bytes':copy.stat().st_size,'native_sha256':sha(copy),'catalog_sha256':sha(catalog)}
def write_candidate_subset(catalog,frame,out):
    old={'E:'+a for a in selected(frame,5)}|{'W:'+ed+':'+str(n) for ed,n,l,w in tc.selected(frame,5)}
    a=out/'five';b=out/'delta';a.mkdir(exist_ok=True);b.mkdir(exist_ok=True)
    src=ro(catalog);counts=[]
    for p,isold in [(a,True),(b,False)]:
        path=p/'candidates.sqlite'
        if not path.exists():
            with sqlite3.connect(path) as d:
                d.execute('create table candidate(id text primary key,unit text,source_id text,language text,word text,gloss text,channel text)')
                d.executemany('insert into candidate values (?,?,?,?,?,?,?)',(r for r in src.execute('select * from candidate order by id') if (r[1] in old)==isold))
        with ro(path) as d:counts.append(count(d,'candidate'))
    need(counts[0]==43026 and sum(counts)==count(src,'candidate'),'prior candidate scope');src.close();return a,b,counts
def incremental(root,archives,sources,glemm,out):
    start=time.monotonic();a,b,counts=write_candidate_subset(root/'experimental-index.sqlite',root/'frame.sqlite',out)
    jobs=[(ed,ar,p/'candidates.sqlite',p) for p in (a,b) for ed,ar in sorted(archives.items())]
    with cf.ProcessPoolExecutor(max_workers=2) as pool:rs=list(pool.map(wiki_job,jobs))
    for p in (a,b):sj.vasmer((p/'candidates.sqlite',sources/'articles.csv',p))
    names=['wiki-ru','wiki-de','vasmer']
    if glemm:
        for p in (a,b):sj.glemm((p/'candidates.sqlite',glemm,p))
        names.append('glemm')
    equal={}
    for name in names:
        with ro(root/'support25'/(name+'.sqlite')) as d:
            d.execute('attach database ? as a',(str(a/(name+'.sqlite')),));d.execute('attach database ? as b',(str(b/(name+'.sqlite')),))
            tables=[n for n, in d.execute("select name from sqlite_master where type='table' and name<>'checkpoint' order by name")]
            for tab in tables:
                q=f'select * from a.{tab} union select * from b.{tab}'
                need(not d.execute(f'select * from ({q}) except select * from main.{tab}').fetchone() and not d.execute(f'select * from main.{tab} except select * from ({q})').fetchone(),'full/delta difference '+name+'.'+tab)
            equal[name]={tab:count(d,tab) for tab in tables}
    r={'prior_candidates':counts[0],'new_candidates':counts[1],'exact_relational_union_equals_full':equal,'seconds':time.monotonic()-start,'dictionary_scans':rs,'glemm_comparison':bool(glemm)}
    atom(out/'incremental.json',r);return r
def preserve(root,archives,frozen,out):
    start=time.monotonic();need(sha(frozen)==FROZEN,'frozen prior archive pin')
    with zipfile.ZipFile(frozen) as z:
        j=json.loads(z.read('index.json'));ev=json.loads(z.read('evaluation.json'))
    prior=[(k,v) for k in ('working','frequencyPending','excluded','deferred') for v in j[k]]
    need(len(prior)==len({v['id'] for _,v in prior})==151,'prior exact scopes')
    d=sqlite3.connect(out/'prior-decisions.sqlite');d.execute('pragma foreign_keys=on')
    d.executescript('''create table plan(id text primary key,payload text);create table scoped_decision(id text primary key,element_id text references plan(id),bucket text,payload text);create table model(id text primary key,payload text);create table owner_task(id text primary key,payload text);create table owner_model_task(id text primary key,payload text);create table source_article(edition text,line integer,raw_sha256 text,payload blob,primary key(edition,line)) without rowid;create table decision_source(id text,edition text,line integer,slot integer,primary key(id,edition,line,slot),foreign key(edition,line) references source_article(edition,line)) without rowid;create table meta(key text primary key,payload text);''')
    wants=collections.defaultdict(list);owners=json.loads((ST61/'owner-decisions.json').read_text())['decisions'];models=json.loads((ST61/'owner-model-decisions.json').read_text())['decisions']
    with d:
        d.executemany('insert into plan values (?,?)',((p['elementId'],canon(p)) for p in j['plans']))
        for bucket,x in prior:
            d.execute('insert into scoped_decision values (?,?,?,?)',(x['id'],x['scope']['elementId'],bucket,canon(x)))
            loc=x.get('identity',{}).get('sourceLocator')
            if loc:
                need(loc['archiveSHA256']==PINS[loc['edition']],'source edition')
                wants[loc['edition'],loc['line']].append((x['id'],loc['slot'],loc['language'],loc['lemma'],loc['rawSHA256'],x['identity']['gloss']))
        d.executemany('insert into model values (?,?)',((m['id'],canon(m)) for m in j['modelRegistry']['models']))
        d.executemany('insert into owner_task values (?,?)',((m['id'],canon(m)) for m in owners))
        d.executemany('insert into owner_model_task values (?,?)',((m['id'],canon(m)) for m in models))
        d.executemany('insert into meta values (?,?)',[('model_registry',canon(j['modelRegistry'])),('documentary_owner_scopes',(ST61/'documentary-owner-scopes.json').read_text()),('original_frozen_sha256',FROZEN),('scope','Only exact prior decisions. No inferred family membership in 25% source frame.')])
    for ed,ar in sorted(archives.items()):
        need(sha(ar)==PINS[ed],'prior source pin');required={n for e,n in wants if e==ed};seen=set()
        with gzip.open(ar,'rb') as f,d:
            for n,raw in enumerate(f,1):
                if n not in required:continue
                x=json.loads(raw);h=hashlib.sha256(raw).hexdigest();d.execute('insert into source_article values (?,?,?,?)',(ed,n,h,raw))
                for i,s,l,w,oldh,g in wants[ed,n]:
                    need(oldh in (h,hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest()) and x['lang_code']==l and unicodedata.normalize('NFC',x['word'])==unicodedata.normalize('NFC',w) and g in x['senses'][s].get('glosses',[]),'old source identity')
                    d.execute('insert into decision_source values (?,?,?,?)',(i,ed,n,s))
                seen.add(n)
                if seen==required:break
        need(seen==required,'missing prior source')
    need(count(d,'plan')==24 and count(d,'model')==42 and count(d,'decision_source')==24 and count(d,'owner_task')==16,'prior preserved')
    need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'prior DB integrity')
    counts={k:count(d,k) for k in ('plan','scoped_decision','model','owner_task','owner_model_task','decision_source')};d.close()
    # Read exact 6.2 aligned candidate and dictionary records from the 25% index.
    doc=json.loads((ST62/'documentary-reading-review.json').read_text())
    scope=sqlite3.connect(':memory:');scope.executescript('create table alignment(unit,element_id);create table candidate(id,unit,language,word);create table candidate_reading(candidate,reading_id);create table reading(id,reading_status);')
    scope.executemany('insert into alignment values (?,?)',((r['unit'],r['element_id']) for r in doc['alignments']))
    catalog=ro(root/'experimental-index.sqlite')
    for a in doc['alignments']:
        scope.executemany('insert into candidate values (?,?,?,?)',catalog.execute('select id,unit,language,word from candidate where unit=?',(a['unit'],)))
    allc={x[0] for x in scope.execute('select id from candidate')}
    sources={ed:ro(root/'support25'/('wiki-'+ed+'.sqlite')) for ed in ('ru','de')}
    exact={}
    for cid in sorted(allc):
        for ed,src in sources.items():
            for n,raw,h in src.execute('select distinct a.line,a.payload,a.raw_sha256 from link k join article a using(line) where k.candidate=?',(cid,)):
                x=json.loads(raw);need(hashlib.sha256(raw).hexdigest()==h,'aligned original article')
                for i,s in enumerate(x.get('senses',[])):
                    rid=rev.rd_id(ed,n,i);status=rev.classify(x,s)
                    if not scope.execute('select 1 from reading where id=?',(rid,)).fetchone():scope.execute('insert into reading values (?,?)',(rid,status))
                    scope.execute('insert into candidate_reading values (?,?)',(cid,rid));exact[cid,rid]=(h,x,s,status)
    reviewed=[]
    for r in doc['reviews']:
        rid=rev.rd_id(r['edition'],r['line'],r['slot']);h,x,s,status=exact[r['candidate'],rid]
        need(h==r['raw_sha256'] and x['lang_code']==r['language'] and x['word']==r['lemma'] and x.get('pos')==r['pos'] and s.get('glosses',[])==r['glosses'] and r['etymology_text'] in x.get('etymology_texts',[]) and status=='unmarked_reading','prior documentary review')
        reviewed.append({**r,'reading_id':rid})
    # Prior scope code is intentionally reused, now against actual 25% exact source readings.
    overlay=od.compile_overlay(scope);overlay['stage62_original_source_db_sha256']=overlay.pop('source_db_sha256');overlay['source_catalog_sha256']=sha(root/'experimental-index.sqlite');overlay['exact_25pct_readings_replayed']=True
    atom(out/'owner-overlay.json',overlay);atom(out/'documentary-replay.json',reviewed)
    for src in sources.values():src.close()
    scope.close();catalog.close()
    r={'frozen_prior_counts':counts,'exact_documentary_readings':len(reviewed),'exact_owner_developer_overlay_rows':len(overlay['decisions']),'explicit_owner_rows':sum(v['authority']=='owner_explicit' for v in overlay['decisions']),'all_previous_decisions_preserved':True,'development_evaluation':ev['overall']['documentedLinguisticDecision']['known_inclusion'],'development_cases':ev['overall']['caseCount'],'independent_new_membership_metrics':None,'seconds':time.monotonic()-start}
    atom(out/'decision-replay.json',r);return r
def main():
    p=argparse.ArgumentParser()
    for x in ('root','native','ru','de','sources','frozen','out'):p.add_argument(x,type=Path)
    p.add_argument('--glemm',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    t=time.monotonic();r={'portable_shards':verify_shards(a.root,a.native)}
    r['prior_decisions']=preserve(a.root,{'ru':a.ru,'de':a.de},a.frozen,a.out)
    atom(a.out/'qa-progress.json',r)
    r['incremental_sources']=incremental(a.root,{'ru':a.ru,'de':a.de},a.sources,a.glemm,a.out)
    r['seconds']=time.monotonic()-t;r['peak_parent_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;r['peak_child_rss_kib']=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss;r['production_changed']=False;atom(a.out/'qa-receipt.json',r)
    print('QA_RESULT '+canon(r),flush=True)
if __name__=='__main__':main()
