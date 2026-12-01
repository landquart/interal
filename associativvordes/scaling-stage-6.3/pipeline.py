#!/usr/bin/env python3
"""Integrated finite source-frame 25% build using the original pinned sources.
No source hypothesis is silently converted into a normative family or membership.
Shards are independently committed, hashed, reusable and preserved.
"""
import argparse,collections,concurrent.futures as cf,gzip,hashlib,json,math,os,resource,shutil,sqlite3,sys,time,unicodedata
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE.parent/'scaling-stage-6.2'),str(HERE.parent/'scaling-stage-6.1')]
import native_compact as nc
import typed_cache as tc
import support_join as sj
import frequency_mass as fm
from historical_links import LANGS, LANGMAP, norm
from element_frame import TYPES,priority
from resource_native import atom,need,limits,selected,sha,canon
import reading_evidence as revid
import relation_context as rc
import formation_frontier as ff
PINS={'ru':'98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da','de':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe','glemm':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'}
ROWS={'ru':2737018,'de':1344153}
DENOM=233933
def ro(p):return nc.ro(p)
def count(d,t):return d.execute('select count(*) from '+t).fetchone()[0]
def equal(a,b,tables):
    with ro(a) as d:
        d.execute('attach database ? as b',(str(b),))
        for t in tables:
            need(not d.execute(f'select * from main.{t} except select * from b.{t}').fetchone() and not d.execute(f'select * from b.{t} except select * from main.{t}').fetchone(),'unequal '+t)
def prefix(a,b,tables):
    with ro(a) as d:
        d.execute('attach database ? as b',(str(b),))
        for t in tables:need(not d.execute(f'select * from main.{t} except select * from b.{t}').fetchone(),'prefix loss '+t)
def build_frame(historical,archives,out):
    t=time.monotonic();p=out/'frame.sqlite';tmp=out/'frame.partial'
    need(set(archives)=={'ru','de'},'both locked editions required for full typed frame')
    for ed,a in archives.items():need(sha(a)==PINS[ed],'edition pin '+ed)
    if p.exists():
        r=json.loads((out/'frame-receipt.json').read_text());need(sha(p)==r['sha256'],'frame checkpoint');return r
    need(not tmp.exists(),'preserve partial frame, restart separately');shutil.copyfile(historical,tmp)
    d=sqlite3.connect(tmp);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
    d.executescript('''create table element(edition text,line integer,language text,word text,pos text,role text,stratum text,priority text,raw_sha256 text,payload blob,selected integer default 0,normative_status text default 'not_assessed',primary key(edition,line)) without rowid;create table reading(edition text,line integer,slot integer,glosses text,payload text,primary key(edition,line,slot),foreign key(edition,line) references element(edition,line)) without rowid;''')
    for ed,archive in sorted(archives.items()):
        with gzip.open(archive,'rb') as f,d:
            for n,raw in enumerate(f,1):
                x=json.loads(raw);p0=x.get('pos');l=x.get('lang_code');w=x.get('word')
                if p0 not in TYPES or not isinstance(w,str) or not isinstance(l,str):continue
                role=TYPES[p0];stratum=role+'|'+(l if l in LANGS else 'other_source_languages')
                d.execute('insert into element(edition,line,language,word,pos,role,stratum,priority,raw_sha256,payload) values (?,?,?,?,?,?,?,?,?,?)',(ed,n,l,w,p0,role,stratum,priority(ed,n),hashlib.sha256(raw).hexdigest(),raw))
                d.executemany('insert into reading values (?,?,?,?,?)',((ed,n,i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))))
        need(n==ROWS[ed],'source row count '+ed)
    need(count(d,'element')==14314,'typed denominator')
    d.close();os.replace(tmp,p)
    sel={}
    for pct,k in [(1,164),(5,730),(25,3591),(100,14314)]:
        rows=tc.selected(p,pct);need(len(rows)==k,'typed prefix count')
        sel[pct]={(e,n) for e,n,l,w in rows}
    need(sel[1]<=sel[5]<=sel[25]<=sel[100],'typed nested prefix')
    # Reconstruct the prior exact frame commitments over the complete ordered source IDs.
    # Historical prefix commitment is independently verified in resource_native.selected.
    for pct,expected in [(1,2361),(5,11711),(25,58496),(100,233933)]:
        need(len(selected(p,pct))+len(sel[pct])==expected,'total scope')
    with ro(p) as d:
        need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'frame integrity')
        for raw,h in d.execute('select payload,raw_sha256 from element'):need(hashlib.sha256(raw).hexdigest()==h,'seed source bytes')
        roles=[list(x) for x in d.execute('select edition,role,count(*) from element group by edition,role order by edition,role')]
        slots=count(d,'reading')
    r={'sha256':sha(p),'bytes':p.stat().st_size,'typed_units':14314,'typed_readings':slots,'roles':roles,'prefix_counts':{str(k):len(v) for k,v in sel.items()},'prefix_sha256':{str(k):hashlib.sha256('\n'.join(f'{e}:{n}' for e,n in sorted(v)).encode()).hexdigest() for k,v in sel.items()},'seconds':time.monotonic()-t}
    atom(out/'frame-receipt.json',r);return r
def typed(frame,archives,out):
    t=time.monotonic();tc.FRAME=sha(frame);cache=out/'typed-cache';cache.mkdir(exist_ok=True)
    jobs=[(ed,str(a),str(frame),str(cache),25) for ed,a in sorted(archives.items())]
    with cf.ProcessPoolExecutor(max_workers=2) as pool:r=list(pool.map(tc.build,jobs))
    results={}
    for pct in (1,5,25):results[str(pct)]=tc.materialize(frame,cache,out/f'typed{pct}',pct)
    inc=tc.materialize(frame,cache,out/'typed25-inc',25,out/'typed5/typed.sqlite')
    tc.eq(out/'typed25/typed.sqlite',out/'typed25-inc/typed.sqlite',['seed','article','link'])
    for a,b in [(1,5),(5,25)]:prefix(out/f'typed{a}/typed.sqlite',out/f'typed{b}/typed.sqlite',['seed','article','link'])
    v={'cache':r,'full':results,'incremental':inc,'equal':True,'seconds':time.monotonic()-t};atom(out/'typed-receipt.json',v);return v
def candidate_projection(native,out,pct,frame):
    """Retain the same native IDs and raw values for all nested prefixes."""
    p=out/f'native{pct}.sqlite'
    if p.exists():return p
    allowed=set(selected(frame,pct));d=sqlite3.connect(p)
    with ro(native) as n,d:
        d.execute('create table candidate(anchor text,native_id text,language text,form text,gloss text,source_line integer,primary key(anchor,native_id)) without rowid')
        d.executemany('insert into candidate values (?,?,?,?,?,?)',(r for r in n.execute('select * from candidate order by anchor,native_id') if r[0] in allowed))
    d.close();return p
def wiki_stream(ed,archive,candidates,out):
    """Independent complete scan with exact source locators, bounded transaction batches.
    Missing source never produces a zero result or a negative membership.
    """
    t=time.monotonic();need(sha(archive)==PINS[ed],'dictionary source lock')
    m,p=sj.lookup(candidates);dest=out/('wiki-'+ed+'.sqlite');tmp=dest.with_suffix('.partial');rec=dest.with_suffix('.json')
    ident={'archive':PINS[ed],'candidates':sha(candidates),'code':sha(Path(__file__))}
    if dest.exists():
        r=json.loads(rec.read_text());need(r['identity']==ident and sha(dest)==r['sha256'],'dictionary checkpoint');return r
    d=sqlite3.connect(tmp);d.execute('pragma cache_size=-32768');d.execute('pragma foreign_keys=on');d.execute('pragma synchronous=FULL')
    d.executescript('''create table if not exists article(line integer primary key,offset integer,length integer,language text,word text,pos text,sense_slots integer,raw_sha256 text,payload blob);
    create table if not exists reading(line integer references article(line),slot integer,glosses text,payload text,primary key(line,slot)) without rowid;
    create table if not exists link(candidate text,line integer references article(line),channel text,primary key(candidate,line,channel)) without rowid;
    create table if not exists checkpoint(id integer primary key check(id=1),line integer,offset integer,identity text);''')
    old=d.execute('select line,offset,identity from checkpoint where id=1').fetchone()
    if old:need(old[2]==canon(ident),'dictionary resume lock');n,offset=old[:2]
    else:n=offset=0;d.execute('insert into checkpoint values (1,0,0,?)',(canon(ident),));d.commit()
    with gzip.open(archive,'rb') as f:
        f.seek(offset)
        for raw in f:
            n+=1;pos=offset;offset+=len(raw);x=json.loads(raw);l=x.get('lang_code');w=x.get('word')
            if l in LANGS and isinstance(w,str):
                w=sj.nfc(w);hits=sj.matches(m,p,l,w)
                if hits:
                    senses=x.get('senses',[]);d.execute('insert into article values (?,?,?,?,?,?,?,?,?)',(n,pos,len(raw),l,w,x.get('pos'),len(senses),hashlib.sha256(raw).hexdigest(),raw))
                    d.executemany('insert into reading values (?,?,?,?)',((n,i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(senses)))
                    d.executemany('insert into link values (?,?,?)',((i,n,ch) for i,ch in sorted(set(hits))))
            if n%50000==0:
                d.execute('update checkpoint set line=?,offset=? where id=1',(n,offset));d.commit()
                limits(out,512*1024**2,128*1024**2)
            if n%500000==0:print('DICTIONARY_PROGRESS',ed,n,flush=True)
        d.execute('update checkpoint set line=?,offset=? where id=1',(n,offset));d.commit()
    need(n==ROWS[ed],'complete dictionary scan')
    for line,raw,h in d.execute('select line,payload,raw_sha256 from article'):
        need(hashlib.sha256(raw).hexdigest()==h,'article bytes')
        x=json.loads(raw);actual=d.execute('select slot,glosses,payload from reading where line=? order by slot',(line,)).fetchall()
        need(actual==[(i,canon(s.get('glosses',[])),canon(s)) for i,s in enumerate(x.get('senses',[]))],'reading preservation')
    need(d.execute('pragma integrity_check').fetchone()==('ok',) and not d.execute('pragma foreign_key_check').fetchall(),'dictionary integrity')
    counts={k:count(d,k) for k in ('article','reading','link')};d.close();os.replace(tmp,dest);r={'identity':ident,'counts':counts,'rows_scanned':n,'sha256':sha(dest),'bytes':dest.stat().st_size,'seconds':time.monotonic()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};atom(rec,r);return r
def wiki_job(args):return wiki_stream(*args)
def candidate_prefix_check(out,pct,older):
    prefix(out/f'support{older}/candidates.sqlite',out/f'support{pct}/candidates.sqlite',['candidate'])
def support(native,frame,archives,glemm,sources,out):
    t=time.monotonic();dirs={}
    for pct in (1,5,25):
        d=out/f'support{pct}';d.mkdir(exist_ok=True)
        nat=candidate_projection(native,out,pct,frame);c=d/'candidates.sqlite'
        if not c.exists():sj.make_candidates(nat,out/f'typed{pct}/typed.sqlite',c)
        dirs[pct]=d
    candidate_prefix_check(out,5,1);candidate_prefix_check(out,25,5)
    with ro(dirs[5]/'candidates.sqlite') as d:need(count(d,'candidate')==43026,'5% candidate regression')
    # Full 25% scans, then exact projections onto prior prefix, not claims of independent smaller builds.
    d=dirs[25];c=d/'candidates.sqlite'
    with cf.ProcessPoolExecutor(max_workers=2) as pool:wiki=list(pool.map(wiki_job,[(ed,a,c,d) for ed,a in sorted(archives.items())]))
    v=sj.vasmer((c,sources/'articles.csv',d))
    g=sj.glemm((c,glemm,d)) if glemm is not None else None
    # Compare original 5% link counts and source reading counts for every available source.
    prev={};expected={'ru':(16543,33062,25145),'de':(9242,18919,14475)}
    for ed in sorted(archives):
        with ro(d/('wiki-'+ed+'.sqlite')) as db:
            db.execute('attach database ? as prior',(str(dirs[5]/'candidates.sqlite'),))
            q="select l.* from link l join prior.candidate c on c.id=l.candidate"
            n=db.execute('select count(*) from ('+q+')').fetchone()[0]
            a=db.execute('select count(distinct line) from ('+q+')').fetchone()[0]
            s=db.execute('select count(*) from reading where line in (select distinct line from ('+q+'))').fetchone()[0]
            need((a,s,n)==expected[ed],'5% source-link regression '+ed);prev[ed]={'articles':a,'readings':s,'links':n}
    if g:
        with ro(d/'glemm.sqlite') as db:
            db.execute('attach database ? as prior',(str(dirs[5]/'candidates.sqlite'),));need(db.execute('select count(*) from link join prior.candidate on candidate=id').fetchone()[0]==575933,'5% GLeMM regression')
    with ro(d/'vasmer.sqlite') as db:
        db.execute('attach database ? as prior',(str(dirs[5]/'candidates.sqlite'),));need(db.execute('select count(*) from link join prior.candidate on candidate=id').fetchone()[0]==315,'5% Vasmer regression')
    r={'wiki':wiki,'vasmer':v,'glemm':g,'glemm_status':'verified' if g else 'unavailable','prior_projection':prev,'seconds':time.monotonic()-t};atom(out/'support-receipt.json',r);return r
def frequencies(root,out):
    t=time.monotonic();c5=out/'support5/candidates.sqlite';c25=out/'support25/candidates.sqlite'
    a=fm.run(root,c5,out/'freq5',2);b=fm.run(root,c25,out/'freq25',2);inc=fm.run(root,c25,out/'freq25-inc',2,out/'freq5/frequency.sqlite')
    equal(out/'freq25/frequency.sqlite',out/'freq25-inc/frequency.sqlite',['source','raw','observation','hit','profile','candidate_profile'])
    with ro(out/'freq5/frequency.sqlite') as d:need(count(d,'profile')==31676 and count(d,'observation')==123863,'prior frequency regression')
    # Recompute every profile by an independent decimal oracle with dynamic counts.
    import decimal
    D=decimal.Decimal;worst=0.;n=0;unknown=0
    with ro(out/'freq25/frequency.sqlite') as d,decimal.localcontext() as ctx:
        ctx.prec=45;by=collections.defaultdict(list);ln=D(301).ln()
        for sid,payload in d.execute('select * from source'):
            s=json.loads(payload);by[s['language']].append(s)
        for l,w,mode,fl,fh,il,ih,detail in d.execute('select * from profile'):
            obs=dict(d.execute('select source,upper from observation where (language,word,mode)=(?,?,?)',(l,w,mode)));cats=collections.defaultdict(list)
            for s in by[l]:cats[s['category']].append(obs[s['id']])
            den=sum(D(str(fm.W[k])) for k in cats);F=D(0);I=D(0);unbounded=False
            for k,vals in cats.items():
                weight=D(str(fm.W[k]))/den
                if None in vals:F+=100*weight;unbounded=True
                else:
                    v=sum(D(str(x)) for x in vals)/len(vals);F+=weight*min(D(100),(D(1)+v).ln()/ln*100);I+=weight*v
            err=abs(float(F)-fh);worst=max(worst,err)
            need(fl==il==0 and err<1e-10 and (ih is None if unbounded else ih is not None and math.isclose(ih,float(I),rel_tol=1e-12,abs_tol=1e-12)),'profile oracle')
            n+=1;unknown+=unbounded
    r={'five':a,'full25':b,'incremental25':inc,'full_incremental_equal':True,'decimal_oracle':{'profiles':n,'max_error':worst,'profiles_unknown_upper_ipm':unknown},'seconds':time.monotonic()-t};atom(out/'frequency-receipt.json',r);return r
def relation(native,sources,out):
    t=time.monotonic();p=out/'native-projection.sqlite'
    with sqlite3.connect(p) as d:
        d.execute('attach database ? as src',(str(native),))
        for tab in ('candidate','evidence','completed'):d.execute('create table native_'+tab+' as select * from src.'+tab)
    # Generalized audited copies of the previous exact algorithm. Only workload pins/counts are parameterized.
    sys.path.insert(0,str(HERE));import relation_general as rg, formation_general as fg
    rg.PINS['index']=sha(p);rg.run(p,sources,out/'relation')
    rel=out/'relation/relation-context.sqlite';fg.PIN=sha(rel);fg.run(rel,out/'formation')
    return {'relation':json.loads((out/'relation/report.json').read_text()),'formation':json.loads((out/'formation/report.json').read_text()),'seconds':time.monotonic()-t}
def finalize(native,frame,out,reports):
    """Shard manifest and a small index catalog. Raw payloads stored once per source shard.
    Distinguish candidate/source coverage/reading slots and unassessed membership.
    """
    t=time.monotonic();p=out/'experimental-index.sqlite';d=sqlite3.connect(p);d.execute('pragma foreign_keys=on');d.execute('pragma cache_size=-32768')
    d.executescript('''create table unit(id text primary key,language text,form text,gloss text,source_role text,canonical_element_id text,normative_status text);
    create table candidate(id text primary key,unit text references unit(id),source_id text,language text,word text,gloss text,channel text);
    create table evidence_state(candidate text primary key references candidate(id),ru_links integer,de_links integer,glemm_links integer,vasmer_links integer,frequency_profiles integer,membership_status text,canonical_sense_id text,canonical_model_id text);
    create table artifact(name text primary key,relative_path text,sha256 text,bytes integer);
    create table status(key text primary key,value text);''')
    paths={'native':native,'typed':out/'typed25/typed.sqlite','frame':frame,'candidates':out/'support25/candidates.sqlite','ru':out/'support25/wiki-ru.sqlite','de':out/'support25/wiki-de.sqlite','vasmer':out/'support25/vasmer.sqlite','frequency':out/'freq25/frequency.sqlite','relation':out/'relation/relation-context.sqlite','formation':out/'formation/formation-frontier.sqlite'}
    if (out/'support25/glemm.sqlite').exists():paths['glemm']=out/'support25/glemm.sqlite'
    for k in ('native','frame','typed','candidates','ru','de','vasmer','frequency','glemm'):
        if k in paths:d.execute('attach database ? as '+k,(str(paths[k]),))
    with d:
        d.execute("insert into unit select 'E:'||a.id,a.language,a.form,a.gloss,'historical_anchor',NULL,'not_assessed' from frame.historical_anchor a join native.completed c on a.id=c.anchor")
        d.execute("insert into unit select 'W:'||e.edition||':'||e.line,e.language,e.word,NULL,e.role,NULL,'not_assessed' from frame.element e join typed.seed s using(edition,line)")
        d.execute('insert into candidate select * from candidates.candidate')
        g="(select candidate,count(*) n from glemm.link group by candidate)" if 'glemm' in paths else "(select null candidate,null n where 0)"
        glemmval="coalesce(g.n,0)" if 'glemm' in paths else 'NULL'
        d.execute(f"""insert into evidence_state with r as (select candidate,count(*) n from ru.link group by candidate),e as (select candidate,count(*) n from de.link group by candidate),g as {g},v as (select candidate,count(*) n from vasmer.link group by candidate),f as (select candidate,count(*) n from frequency.candidate_profile group by candidate)
        select c.id,coalesce(r.n,0),coalesce(e.n,0),{glemmval},coalesce(v.n,0),coalesce(f.n,0),'not_assessed',NULL,NULL from candidate c left join r on c.id=r.candidate left join e on c.id=e.candidate left join g on c.id=g.candidate left join v on c.id=v.candidate left join f on c.id=f.candidate""")
        need(count(d,'unit')==58496,'total units')
        need(count(d,'candidate')==count(d,'evidence_state'),'candidate completion')
        need(not d.execute('select 1 from evidence_state where frequency_profiles=0 limit 1').fetchone(),'frequency tasks missing')
        for k,v in paths.items():d.execute('insert into artifact values (?,?,?,?)',(k,os.path.relpath(v,out),sha(v),v.stat().st_size))
        d.execute('insert into status values (?,?)',('source_frame',canon({'denominator':DENOM,'processed':58496,'GLeMM_available':'glemm' in paths,'canonical_memberships_new':0,'unassessed_membership_is_not_negative':True})))
    # Full raw-link identity checks, independent of source retrieval.
    for k in ('ru','de','vasmer','glemm'):
        if k in paths:need(not d.execute(f'select candidate from {k}.link except select id from main.candidate').fetchone(),'orphan source link '+k)
    need(not d.execute('select candidate from frequency.candidate_profile except select id from main.candidate').fetchone(),'orphan frequency')
    need(d.execute('pragma main.integrity_check').fetchone()==('ok',) and not d.execute('pragma main.foreign_key_check').fetchall(),'catalog integrity')
    bylang=[list(r) for r in d.execute('select c.language,count(*),sum(e.ru_links>0),sum(e.de_links>0),sum(e.glemm_links>0),sum(e.vasmer_links>0),sum(e.ru_links+e.de_links+coalesce(e.glemm_links,0)+e.vasmer_links>0) from candidate c join evidence_state e on c.id=e.candidate group by c.language order by c.language')]
    roles=dict(d.execute('select source_role,count(*) from unit group by source_role'))
    c=count(d,'candidate');units=count(d,'unit');counts=[list(r) for r in d.execute('select channel,count(*) from candidate group by channel')];d.close()
    # Deterministic new-data diagnostic, sampled before documentary interpretation, per-language.
    # Export original source text and locators, never automatic membership labels.
    sample=[]
    with ro(p) as db,ro(out/'relation/relation-context.sqlite') as rel:
        db.execute('attach database ? as ru',(str(paths['ru']),));db.execute('attach database ? as de',(str(paths['de']),))
        old=set(selected(frame,5))
        for l in LANGS:
            rows=[]
            for cid,unit,w,form,g in db.execute("select c.id,c.unit,c.word,u.form,u.gloss from candidate c join unit u on u.id=c.unit join evidence_state e on e.candidate=c.id where c.language=? and c.channel='etymdb' and (e.ru_links>0 or e.de_links>0) and length(trim(u.gloss))>0",(l,)):
                if unit[2:] in old:continue
                route=rel.execute('select route_status from candidate_path where anchor=? and native_id=?',(unit[2:],cid.split(':')[-1])).fetchone()[0]
                key=hashlib.sha256(('stage63-diagnostic-v1:'+cid).encode()).hexdigest()
                rows.append((key,cid,unit,w,form,g,route))
            for route in sorted(set(r[-1] for r in rows)):
                candidates=sorted(r for r in rows if r[-1]==route)
                for key,cid,unit,w,form,g,route0 in candidates[:2]:
                    proofs=[]
                    for ed in ('ru','de'):
                        for line,raw,h in db.execute(f'select a.line,a.payload,a.raw_sha256 from {ed}.link k join {ed}.article a using(line) where k.candidate=? order by a.line',(cid,)):
                            x=json.loads(raw);proofs.append({'edition':ed,'line':line,'raw_sha256':h,'word':x.get('word'),'pos':x.get('pos'),'glosses':[s.get('glosses',[]) for s in x.get('senses',[])],'etymology':x.get('etymology_texts',[])})
                    sample.append({'id':cid,'language':l,'unit':unit,'anchor_form':form,'anchor_gloss':g,'word':w,'route':route0,'proofs':proofs,'selection_hash':key})
    atom(out/'diagnostic-sample.json',sample)
    r={'schema':'stage63-source-sharded-experiment/1','units':units,'denominator':DENOM,'fraction':units/DENOM,'candidates':c,'source_roles':roles,'channels':counts,'coverage_columns':['language','candidates','ru','de','glemm','vasmer','any_available_support'],'by_language':bylang,'all_source_tasks':{'ru':True,'de':True,'frequency':True,'etymdb':True,'vasmer':True,'glemm':'glemm' in paths},'canonical_memberships_new':0,'canonical_models_new':0,'unassessed_candidates':c,'diagnostic_sample_size':len(sample),'diagnostic_sample_sha256':sha(out/'diagnostic-sample.json'),'catalog_sha256':sha(p),'catalog_bytes':p.stat().st_size,'shard_bytes':sum(x.stat().st_size for x in paths.values()),'shards':{k:{'path':os.path.relpath(v,out),'sha256':sha(v),'bytes':v.stat().st_size} for k,v in paths.items()},'seconds':time.monotonic()-t,'production_changed':False,'stage63_complete':False}
    atom(out/'catalog-receipt.json',r);print('CATALOG_RESULT '+canon(r),flush=True);return r
def main():
    p=argparse.ArgumentParser()
    for x in ('sources','native','historical','ru','de','frequency','out'):p.add_argument(x,type=Path)
    p.add_argument('--glemm',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    t=time.monotonic();archives={'ru':a.ru,'de':a.de};reports={}
    def phase(name,f):
        limits(a.out,2*1024**3,128*1024**2);start=time.monotonic();v=f();reports[name]={'seconds':time.monotonic()-start,'receipt':v};atom(a.out/'pipeline-progress.json',reports);print('PHASE',name,reports[name]['seconds'],flush=True)
    phase('frame',lambda:build_frame(a.historical,archives,a.out));frame=a.out/'frame.sqlite'
    phase('typed',lambda:typed(frame,archives,a.out))
    phase('support',lambda:support(a.native,frame,archives,a.glemm,a.sources,a.out))
    phase('frequency',lambda:frequencies(a.frequency,a.out))
    phase('relations_and_models',lambda:relation(a.native,a.sources,a.out))
    phase('catalog',lambda:finalize(a.native,frame,a.out,reports))
    r={'schema':'stage63-integrated-experiment/1','phases':reports,'wall_seconds':time.monotonic()-t,'peak_parent_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'disk_free_bytes':shutil.disk_usage(a.out).free,'all_available_components_processed':True,'production_changed':False,'stage63_complete':False};atom(a.out/'pipeline-receipt.json',r)
    print('PIPELINE_SUMMARY '+canon({'seconds':r['wall_seconds'],'parent_peak_rss_kib':r['peak_parent_rss_kib'],'child_peak_rss_kib':r['peak_child_rss_kib'],'phase_seconds':{k:v['seconds'] for k,v in reports.items()},'frequency':reports['frequency']['receipt']['decimal_oracle'],'formation':reports['relations_and_models']['receipt']['formation']['by_status'],'relation_routes':reports['relations_and_models']['receipt']['relation']['candidate_route_status'],'catalog':reports['catalog']['receipt']}),flush=True)
if __name__=='__main__':main()
