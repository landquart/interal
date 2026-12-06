#!/usr/bin/env python3
"""Stage 6.4.3: locked IPM replay + F-only model ranking on the current index.
Research copy only; no membership or owner decision edits. Python 3.10+.
"""
import argparse, collections, gzip, hashlib, json, math, os, sqlite3, tempfile, unicodedata
from pathlib import Path
W={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def check(p,h):
    if not h or sha(p)!=h:raise ValueError('input lock mismatch: '+str(p))
def rows(p):
    with gzip.open(p,'rt',encoding='utf8') as f:yield from map(json.loads,f)
def norm(s):return unicodedata.normalize('NFC',s)
def broad(s):return ''.join(c for c in unicodedata.normalize('NFD',norm(s).lower()) if not unicodedata.category(c).startswith('M'))
def interval(v):
    lo,hi=v
    def ok(x):return type(x) in (int,float) and math.isfinite(x) and x>=0
    if not ok(lo) or (hi is not None and (not ok(hi) or hi<lo)):raise ValueError('invalid IPM interval')
    return [lo,hi]
def meet(a,b):
    lo=max(a[0],b[0]);hi=min((x for x in (a[1],b[1]) if x is not None),default=None)
    if hi is not None and lo>hi:raise ValueError('conflicting frequency evidence')
    return [lo,hi]
def score(v):return 100 if v is None else min(100,100*math.log1p(v)/math.log(301))
def recalc(cfg,obs):
    if set(cfg)!=set(obs) or not cfg:raise ValueError('source roster mismatch')
    cats=collections.defaultdict(list)
    for i,v in obs.items():cats[cfg[i]['category']].append(interval(v))
    weight=math.fsum(W[k] for k in cats);out={}
    for k,v in sorted(cats.items()):
        means=[None if any(x[j] is None for x in v) else math.fsum(x[j] for x in v)/len(v) for j in (0,1)]
        out[k]={'mean_IPM':means,'F':list(map(score,means)),'weight':W[k]/weight}
    return [min(100,math.fsum(r['weight']*r['F'][j] for r in out.values())) for j in (0,1)],out

def observe(s,w,hits):
    exact=[r for r in hits if norm(r[1])==norm(w)];variants=[r for r in hits if norm(r[1])!=norm(w)]
    value=math.fsum(r[2] for r in exact) if exact else None
    if variants:hi=None;state='normalization_or_alias_not_closed'
    elif exact:hi=value;state='spelling_aggregate_not_lexeme'
    elif s['coverage']=='full':hi=0;state='full_list_absent'
    elif s['coverage']=='truncated':hi=s.get('cutoffIpm');state='truncated_absent'
    else:hi=None;state='coverage_unknown_absent'
    return {'IPM':interval([0,hi]),'observed_exact_spelling_IPM':value,'exact_rows':exact,'variant_rows':variants,'state':state}
def scan(s,p,words,allow_missing):
    if not p.is_file():
        if not allow_missing:raise FileNotFoundError(p)
        return None
    check(p,s['sha256'])
    if p.stat().st_size!=s['bytes']:raise ValueError('source size mismatch')
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d:raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    with p.open(encoding='utf8') as f:data=json.load(f,object_pairs_hook=unique)
    if len(data)!=s['records']:raise ValueError('source record count mismatch')
    wanted={broad(w) for w in words};hits=collections.defaultdict(list)
    for rank,row in data.items():
        if not rank.isdigit() or len(row)!=1:raise ValueError('bad source row')
        (w,n),=row.items();interval([n,n]);k=broad(w)
        if k in wanted:hits[k].append((rank,w,n))
    return {w:observe(s,w,sorted(hits[broad(w)])) for w in sorted(words)}
def rank(pool):
    floor=max((v[0] for v in pool.values()),default=0)
    possible=sorted(i for i,v in pool.items() if v[1]>=floor)
    return {'possible_representatives':possible,'representative_in_bound_pool':possible[0] if len(possible)==1 else None,'F':[floor,max((v[1] for v in pool.values()),default=0)]}
def gzwrite(p,rs):p.write_bytes(gzip.compress(''.join(canon(r)+'\n' for r in rs).encode(),mtime=0))

def run(index,index_sha,root,out,allow_missing=False,evidence=None,evidence_sha=None,decisions=None,decisions_sha=None,prior_rank=None,prior_rank_sha=None):
    check(index,index_sha)
    if out.exists():raise FileExistsError(out)
    old=sqlite3.connect(index.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
    cfg={i:json.loads(p)['lock'] for i,p in old.execute('select id,payload from ipm_source')}
    lex=list(old.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'))
    ids={i:(l,w) for i,l,w,*_ in lex};words=collections.defaultdict(set);bylang=collections.defaultdict(dict)
    for i,l,w,*_ in lex:words[l].add(w)
    extra=collections.defaultdict(list)
    if evidence:
        check(evidence,evidence_sha);seen=set()
        for r in rows(evidence):
            i,sid=r['lexeme'],r['source'];k=(i,sid,r['evidence_id'])
            if k in seen or ids.get(i)!=(r['language'],r['word']) or sid not in cfg or cfg[sid]['language']!=r['language'] or cfg[sid]['sha256']!=r['source_sha256'] or r['scope']!='verified_lexeme_not_sense' or r.get('sense_IPM_certified') is not False:raise ValueError('unverified lexical evidence '+str(k))
            interval(r['IPM']);seen.add(k)
            for m in r.get('archived_bindings',[]):
                if old.execute('select lexeme_id,sense_id,family from membership where id=?',(m['scope'],)).fetchone()!=(i,m['sense_locator'],m['family']):raise ValueError('evidence membership identity drift')
            extra[i,sid].append(r)
    overlays=[]
    if decisions:
        check(decisions,decisions_sha);seen=set()
        for d in json.loads(decisions.read_text(encoding='utf8')):
            scope=d['scope'];prev=d['previous'];v=old.execute('select payload from direct_model_review where scope=?',(scope,)).fetchone()
            if scope in seen or v is None or json.loads(v[0])!=prev or ids.get(d['lexeme'])!=(d['language'],d['decision']['word']) or any(d[k]!=prev[k] for k in ('scope','lexeme','family','language','sense')):raise ValueError('formation decision identity drift')
            seen.add(scope);overlays.append(d)
    previous={}
    if prior_rank:
        check(prior_rank,prior_rank_sha);previous={r['model']:r for r in rows(prior_rank)}
    scans={};status={};stats=collections.Counter();conflicts=[]
    for sid,s in sorted(cfg.items()):
        l=s['language'];parts=Path(sid).parts
        if len(parts)!=2 or parts[0]!=l or parts[1] in ('.','..') or s['category'] not in W or s['coverage'] not in ('full','truncated','unknown') or s.get('rawDuplicateKeys',0)!=0:raise ValueError('invalid source lock')
        bylang[l][sid]=s;scans[sid]=scan(s,root/sid,words[l],allow_missing);status[sid]='verified' if scans[sid] is not None else 'unavailable'
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        t=Path(tmp);db=sqlite3.connect(t/'index.sqlite');old.backup(db);db.execute('pragma foreign_keys=on')
        db.execute('create table if not exists stage643_ipm_rescan(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id)) without rowid')
        db.execute('create table if not exists stage643_working_formation(scope text primary key,payload text not null) without rowid')
        blocked=set()
        for i,l,w,lo,hi,p in lex:
            v=json.loads(p);ipm=dict(v['IPM']);updates={};seen={r.get('evidence_id'):r for r in v.get('source_evidence',[]) if r.get('evidence_id')}
            if v.get('conflicts'):blocked.add(i);stats['prior_conflicts']+=1;continue
            if set(ipm)!=set(bylang[l]):raise ValueError('IPM roster drift: '+i)
            try:
                for sid,iv in sorted(ipm.items()):
                    obs=scans[sid][w] if scans[sid] is not None else None;z=interval(iv);fresh=[]
                    if obs:z=meet(z,obs['IPM'])
                    for r in extra[i,sid]:
                        eid=r['evidence_id'];z=meet(z,r['IPM'])
                        if eid in seen:
                            if seen[eid]!=r:raise ValueError('evidence ID drift')
                        else:fresh.append(r)
                    if obs is not None:db.execute('insert or replace into stage643_ipm_rescan values(?,?,?)',(i,sid,canon(obs)));stats['source_observations']+=1
                    if z!=iv or fresh:updates[sid]=(z,obs,fresh);ipm[sid]=z
                f,cats=recalc(bylang[l],ipm);final=f[:]
                for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
                final=meet(final,[lo,hi])
            except ValueError as exc:
                blocked.add(i);conflicts.append({'lexeme':i,'word':w,'error':str(exc)});continue
            if not updates:continue
            typed=bool(v.get('typed_frequency') or any(r['IPM'][0]>0 for _,_,rs in updates.values() for r in rs))
            for sid,(z,obs,fresh) in updates.items():
                row=db.execute('select evidence,state,lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
                if row is None:raise ValueError('missing lexeme/source row')
                e,state,point=json.loads(row[0]),row[1],row[2];e.setdefault('proofs',[]).extend(fresh)
                if obs is not None:e.setdefault('rescans',[]).append({'source_sha256':cfg[sid]['sha256'],'observation':obs})
                if any(r['IPM'][0]==r['IPM'][1] and r['IPM'][0]>0 for r in fresh):point=z[0];state='verified_point';stats['new_verified_points']+=1
                elif point is None:state='bounded_interval' if z[1] is not None else state
                db.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,lexical_point_ipm=?,evidence=? where lexeme_id=? and source_id=?',(*z,state,point,canon(e),i,sid));v.setdefault('source_evidence',[]).extend(fresh);stats['updated_IPM_rows']+=1
            v.update(IPM=ipm,source_F=f,categories=cats,F=final,typed_frequency=typed)
            db.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));db.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id in (select id from membership where lexeme_id=?)',(*final,int(typed),i));stats['updated_lexemes']+=1
        freq={i:([0,100] if i in blocked else [lo,hi]) for i,lo,hi in db.execute('select id,F_lower,F_upper from ipm_lexeme')}
        mids={i:(f,l) for i,f,l in db.execute('select id,family,language from model')};supports=collections.defaultdict(set)
        for m,i,s in db.execute('select b.model_id,m.lexeme_id,m.id from binding b join membership m on b.membership_id=m.id'):supports[m,i].add(s)
        pools=collections.defaultdict(dict)
        for m,i in supports:pools[m][i]=freq[i]
        baseline=[];working=[]
        for m,(f,l) in sorted(mids.items()):
            p=previous.get(m,{});r=rank(pools[m]);baseline.append({'model':m,'family':f,'language':l,**r,'candidates':pools[m],'open_internal_competitors':p.get('open_internal_competitors',[]),'open_external_competitors':p.get('open_external_competitors',[]),'open_prior_competitors':p.get('open_prior_competitors',[]),'coverage_complete':False,'global_certified':False})
        work={m:dict(pools[m]) for m in mids};wm=dict(mids)
        for d in overlays:
            db.execute('insert or replace into stage643_working_formation values(?,?)',(d['scope'],canon(d)));i=d['lexeme'];m=d['decision']['model']
            for (mid,le),scopes in supports.items():
                if le==i and scopes=={d['scope']}:work[mid].pop(i,None)
            if m is not None:
                identity=(d['family'],d['language'])
                if m in wm and wm[m]!=identity:raise ValueError('model identity drift')
                wm[m]=identity;work.setdefault(m,{})[i]=freq[i]
        for m,(f,l) in sorted(wm.items()):working.append({'model':m,'family':f,'language':l,**rank(work[m]),'candidates':work[m],'conditional_only':True,'global_certified':False})
        db.commit()
        if db.execute('pragma integrity_check').fetchall()!=[('ok',)] or db.execute('pragma foreign_key_check').fetchall():raise ValueError('SQLite integrity failure')
        for tab in ('membership','model','owner_model_resolution','residual','ipm_source'):
            q='select * from '+tab+' order by 1'
            if db.execute(q).fetchall()!=old.execute(q).fetchall():raise ValueError('frozen table changed '+tab)
        q='select membership_id,model_id from binding order by 1,2'
        if db.execute(q).fetchall()!=old.execute(q).fetchall():raise ValueError('binding identity drift')
        db.close();old.close();gzwrite(t/'rank.jsonl.gz',baseline);gzwrite(t/'working-rank.jsonl.gz',working)
        receipt={'index_sha256':index_sha,'output_sha256':sha(t/'index.sqlite'),'rank_sha256':sha(t/'rank.jsonl.gz'),'working_rank_sha256':sha(t/'working-rank.jsonl.gz'),'source_status':status,'evidence_sha256':evidence_sha if evidence else None,'decisions_sha256':decisions_sha if decisions else None,'counts':dict(stats),'conflicts':conflicts,'models':len(baseline),'working_models':len(working),'unique_bound_pool':sum(r['representative_in_bound_pool'] is not None for r in baseline),'working_unique_bound_pool':sum(r['representative_in_bound_pool'] is not None for r in working),'working_dispositions':len(overlays),'global_certified':0,'stage_completed':False}
        (t/'receipt.json').write_text(canon(receipt)+'\n',encoding='utf8');os.rename(t,out)
    return receipt
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('index','source-root','out','evidence','decisions','prior-rank'):p.add_argument('--'+k,type=Path,required=k in ('index','source-root','out'))
    for k in ('index-sha','evidence-sha','decisions-sha','prior-rank-sha'):p.add_argument('--'+k,required=k=='index-sha')
    p.add_argument('--allow-missing',action='store_true');a=p.parse_args()
    print(canon(run(a.index,a.index_sha,a.source_root,a.out,a.allow_missing,a.evidence,a.evidence_sha,a.decisions,a.decisions_sha,a.prior_rank,a.prior_rank_sha)))
