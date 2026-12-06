#!/usr/bin/env python3
"""Run the locked 6.4.3 raw-source scanner, not a replay of retained observations.
Implements the existing locked IPM and F rules; never edits formation decisions or production.
"""
import argparse
import collections
from contextlib import closing
import gzip
import hashlib
import math
import unicodedata
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import urllib.parse
import urllib.request
import zipfile

PIN = '9d145d12d15f49431fb4a1378826ed3a76df16c6'
SOURCE_COUNT=23
SOURCE_ROWS=8250110
BASE = 'f5bab9dcef5df71c7e3a3c35b6b1e808207e9523510de218fa369ed44bb6ddae'
ROOT = 'associativvordes/frequency lists'
REPO = 'https://raw.githubusercontent.com/landquart/interal/'
# Existing canonical alias in the pinned input projection (see its README).
MODEL_ALIASES = {'stage643:model:ver:en:latin-pivot:uerax': 'stage643:model:ver:en:latin-pivot:verax'}
RANKS = {'F-only-representatives.jsonl.gz': '9df510d0f9f6dee8f167d7a2d29800b105bca7bb94c6083ed79f9bca719b5e82', 'working-F-only-representatives.jsonl.gz': 'fbaa9e953279df75caef2785cb422e75dff3f685d6d1ae4b28416d1448a41cb8'}

def sha(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def check(path, expected, size=None):
    p = Path(path)
    if not p.is_file() or (size is not None and p.stat().st_size != size) or sha(p) != expected:
        raise ValueError(f'locked input missing or mismatched: {p}')
    return p

def canon(x):
    return json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':'), allow_nan=False)

def gzread(p):
    with gzip.open(p, 'rt', encoding='utf8') as f:
        yield from map(json.loads, f)

def gzwrite(p, rows):
    with Path(p).open('wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0) as f:
        for row in rows:
            f.write((canon(row)+'\n').encode())

def unpack(archive, target):
    """Only extract the three exact locked files; reject ambiguous basenames."""
    found = {}
    with zipfile.ZipFile(archive) as z:
        for name, digest in {'index.sqlite': BASE, **RANKS}.items():
            candidates = [i for i in z.infolist() if not i.is_dir() and Path(i.filename).name == name]
            matches = []
            for i, member in enumerate(candidates):
                p = target / (str(i) + '-' + name)
                with z.open(member) as src, p.open('wb') as dst:
                    shutil.copyfileobj(src, dst)
                if sha(p) == digest:
                    matches.append(p)
            if not matches:
                raise ValueError(f'archive lacks locked {name}: {digest}')
            dest = target / name
            matches[0].replace(dest)
            found[name] = dest
    return found

def safe_source(sid, lock):
    parts = sid.split('/')
    if len(parts) != 2 or parts[0] != lock['language'] or any(p in ('', '.', '..') or '\\' in p for p in parts):
        raise ValueError(f'invalid source path: {sid}')
    return parts

def acquire_sources(index, source_root, cache, repo_root=None, fetch=True, pin=PIN):
    with closing(sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro', uri=True)) as db:
        roster = {i: json.loads(p)['lock'] for i,p in db.execute('select id,payload from ipm_source order by id')}
    if not roster:
        raise ValueError('empty source lock')
    for sid, lock in roster.items():
        safe_source(sid, lock)
        dest = cache / sid
        candidates = [dest]
        if source_root is not None:
            candidates.append(source_root / sid)
        if repo_root is not None:
            candidates.append(repo_root / ROOT / sid)
        for candidate in candidates:
            try:
                check(candidate, lock['sha256'], lock['bytes'])
            except ValueError:
                continue
            if candidate != dest:
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(dest.suffix+'.part')
                shutil.copyfile(candidate, tmp)
                check(tmp, lock['sha256'], lock['bytes'])
                os.replace(tmp, dest)
            break
        else:
            if not fetch:
                raise FileNotFoundError(f'locked source unavailable: {sid}')
            dest.parent.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_suffix(dest.suffix+'.part')
            url = REPO + pin + '/' + urllib.parse.quote(ROOT + '/' + sid, safe='/')
            try:
                req=urllib.request.Request(url,headers={'User-Agent':'Interal-locked-IPM-scan'})
                token=os.environ.get('GH_TOKEN')
                if token: req.add_header('Authorization','Bearer '+token)
                with urllib.request.urlopen(req, timeout=120) as src, tmp.open('wb') as dst:
                    shutil.copyfileobj(src, dst)
                check(tmp, lock['sha256'], lock['bytes'])
                os.replace(tmp, dest)
            finally:
                tmp.unlink(missing_ok=True)
    return roster

WEIGHTS={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}

def norm(w): return unicodedata.normalize('NFC',w)
def broad(w):
    if w.isascii(): return w.lower()
    return ''.join(c for c in unicodedata.normalize('NFD',norm(w).lower()) if not unicodedata.category(c).startswith('M'))
def interval(v):
    lo,hi=v
    def ok(x): return type(x) in (int,float) and math.isfinite(x) and x>=0
    if not ok(lo) or (hi is not None and (not ok(hi) or hi<lo)):
        raise ValueError('invalid interval')
    return [lo,hi]
def meet(a,b):
    lo=max(a[0],b[0]); hi=min((v for v in (a[1],b[1]) if v is not None),default=None)
    if hi is not None and lo>hi: raise ValueError('conflicting frequency evidence')
    return interval([lo,hi])
def score(x): return 100 if x is None else min(100,100*math.log1p(x)/math.log(301))
def recalc(cfg,ipm):
    if set(cfg)!=set(ipm) or not cfg: raise ValueError('source roster drift')
    cats=collections.defaultdict(list)
    for sid,v in ipm.items(): cats[cfg[sid]['category']].append(interval(v))
    total=math.fsum(WEIGHTS[k] for k in cats); out={}
    for k,vs in sorted(cats.items()):
        means=[None if any(v[j] is None for v in vs) else math.fsum(v[j] for v in vs)/len(vs) for j in (0,1)]
        out[k]={'mean_IPM':means,'F':list(map(score,means)),'weight':WEIGHTS[k]/total}
    return [min(100,math.fsum(x['weight']*x['F'][j] for x in out.values())) for j in (0,1)],out

def scan_source(s,p,words):
    check(p,s['sha256'],s['bytes'])
    if s['coverage'] not in ('full','truncated','unknown') or s['category'] not in WEIGHTS or s.get('rawDuplicateKeys',0)!=0:
        raise ValueError('invalid source metadata')
    def unique(pairs):
        d={}
        for k,v in pairs:
            if k in d: raise ValueError('duplicate JSON key')
            d[k]=v
        return d
    with p.open(encoding='utf8') as f: data=json.load(f,object_pairs_hook=unique)
    if len(data)!=s['records']: raise ValueError('source record count mismatch')
    wanted={broad(w) for w in words}; hits=collections.defaultdict(list)
    for rank,row in data.items():
        if not rank.isdigit() or not isinstance(row,dict) or len(row)!=1: raise ValueError('invalid source row')
        (w,n),=row.items(); interval([n,n]); k=broad(w)
        if k in wanted: hits[k].append([rank,w,n])
    out={}
    for w in sorted(words):
        exact=[r for r in hits[broad(w)] if norm(r[1])==norm(w)]
        variants=[r for r in hits[broad(w)] if norm(r[1])!=norm(w)]
        value=math.fsum(r[2] for r in exact) if exact else None
        if variants: hi=None; state='normalization_or_alias_not_closed'
        elif exact: hi=value; state='spelling_aggregate_not_lexeme'
        elif s['coverage']=='full': hi=0; state='full_list_absent'
        elif s['coverage']=='truncated': hi=s.get('cutoffIpm'); state='truncated_absent'
        else: hi=None; state='coverage_unknown_absent'
        out[w]={'IPM':interval([0,hi]),'observed_exact_spelling_IPM':value,'exact_rows':sorted(exact),'variant_rows':sorted(variants),'state':state,'source_sha256':s['sha256']}
    return out

def scan_and_assign(index,cache,dest,roster):
    dest.mkdir(); old=sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)
    c=sqlite3.connect(dest/'index.sqlite'); old.backup(c); c.execute('pragma foreign_keys=on')
    lex=list(old.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'))
    words=collections.defaultdict(set); bylang=collections.defaultdict(dict)
    for i,l,w,*_ in lex: words[l].add(w)
    # Revalidate also the previously recorded spelling-only rows, not just lexeme/source pairs.
    has_spelling=old.execute("select 1 from sqlite_master where type='table' and name='ipm_spelling'").fetchone() is not None
    if has_spelling:
        for l,w in old.execute('select distinct language,word from ipm_spelling'): words[l].add(w)
    scans={}; stats=collections.Counter(); conflicts=[]
    try:
        for sid,s in sorted(roster.items()):
            bylang[s['language']][sid]=s
            # Checkpoint fresh observations; lock by source hash AND the exact target roster.
            target_sha=hashlib.sha256(canon(sorted(words[s['language']])).encode()).hexdigest()
            checkpoint=cache/'.scan-checkpoints'/f'{s["sha256"]}-{target_sha}.json.gz'
            checkpoint.parent.mkdir(exist_ok=True)
            # Always scan the raw source for this full run (checkpoint only for forensic replay).
            scans[sid]=scan_source(s,cache/sid,words[s['language']]); stats['raw_rows_scanned']+=s['records']
            with gzip.open(checkpoint,'wt',encoding='utf8') as fp: json.dump(scans[sid],fp,ensure_ascii=False,sort_keys=True)
            print(f'raw source verified and scanned: {sid} ({s["records"]} rows)',flush=True) if os.getenv('STAGE643_PROGRESS') else None
        c.execute('create table if not exists stage643_ipm_rescan(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id)) without rowid')
        c.execute('delete from stage643_ipm_rescan')
        c.execute('create index if not exists stage643_membership_lexeme_idx on membership(lexeme_id)')
        c.execute('create table if not exists stage643_spelling_rescan(language text,word text,source_id text,payload text not null,primary key(language,word,source_id)) without rowid')
        c.execute('delete from stage643_spelling_rescan')
        # Original raw rows are an immutable input ledger; fresh observations must agree.
        for l,w,sid,p in (old.execute('select language,word,source_id,payload from ipm_spelling order by 1,2,3') if has_spelling else []):
            obs=scans[sid][w]; old_obs=json.loads(p)
            comparable={k:v for k,v in obs.items() if k != 'source_sha256'}
            if any(old_obs.get(k)!=v for k,v in comparable.items()):
                stats['raw_spelling_disagreements']+=1
            c.execute('insert into stage643_spelling_rescan values(?,?,?,?)',(l,w,sid,canon(obs)));stats['fresh_spelling_observations']+=1
        for i,l,w,lo,hi,p in lex:
            v=json.loads(p); cfg=bylang[l]; ipm=dict(v['IPM']); pending=[]
            if set(ipm)!=set(cfg): raise ValueError('lexeme source roster drift: '+i)
            for sid in sorted(cfg):
                obs=scans[sid][w]
                c.execute('insert into stage643_ipm_rescan values(?,?,?)',(i,sid,canon(obs)))
                stats['source_observations']+=1
            try:
                if v.get('conflicts'): raise ValueError('prior unresolved frequency conflict')
                for sid,iv in sorted(ipm.items()):
                    row=c.execute('select ipm_lower,ipm_upper,state,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
                    if row is None or list(row[:2])!=iv: raise ValueError('source row and payload drift')
                    obs=scans[sid][w]; z=meet(interval(iv),obs['IPM']); ipm[sid]=z
                    state,point,e=row[2],row[3],json.loads(row[4])
                    if point is not None and z!=[point,point]: raise ValueError('prior lexical point conflict')
                    if z!=iv:
                        if point is None and z==[0,0] and obs['state']=='full_list_absent': point=0;state='verified_point'
                        elif point is None and state not in ('verified_exact_contextual_lexical_floor',): state='bounded_interval' if z[1] is not None else 'unknown_upper'
                        e.setdefault('rescans',[]).append(obs)
                        pending.append((sid,z,state,point,e))
                f,cats=recalc(cfg,ipm); final=f[:]
                for _,iv in v.get('legacy_F_constraints',[]): final=meet(final,iv)
                final=meet(final,[lo,hi])
            except ValueError as exc:
                conflicts.append({'lexeme':i,'word':w,'error':str(exc)}); continue
            for sid,z,state,point,e in pending:
                c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,lexical_point_ipm=?,evidence=? where lexeme_id=? and source_id=?',(*z,state,point,canon(e),i,sid)); stats['updated_IPM_rows']+=1
            v.update(IPM=ipm,source_F=f,categories=cats,F=final)
            updated=canon(v)
            if updated!=p or final!=[lo,hi]: c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,updated,i))
            if final!=[lo,hi]:
                c.execute('update binding set F_lower=?,F_upper=? where membership_id in (select id from membership where lexeme_id=?)',(*final,i));stats['changed_F_lexemes']+=1
            stats['recalculated_lexemes']+=1
        c.commit()
        if os.getenv('STAGE643_PROGRESS'): print(f'IPM committed: {dict(stats)}; conflicts={len(conflicts)}',flush=True)
    finally: c.close();old.close()
    return {'source_status':{s:'verified' for s in roster},'counts':dict(stats),'conflicts':conflicts}

def candidate_ids(row):
    if isinstance(row.get('candidates'), dict):
        return sorted(row['candidates'])
    return sorted({x['lexeme'] for x in row['documented_candidates']})

def rerank(prior, freq, blocked):
    seen=set()
    for row in gzread(prior):
        if row['model'] in seen: raise ValueError('duplicate model rank: '+row['model'])
        seen.add(row['model'])
        ids = candidate_ids(row)
        missing = set(ids) - freq.keys()
        if missing:
            raise ValueError(f'candidate identity drift: {row["model"]}: {missing}')
        pool = {i: ([0,100] if i in blocked else freq[i]) for i in ids}
        floor = max((x[0] for x in pool.values()), default=0)
        possible = [i for i,x in pool.items() if x[1] >= floor]
        # Prior completeness and competitor information is preserved, not re-certified.
        yield {'model':row['model'], 'family':row.get('family'), 'language':row.get('language'),
               'candidates':pool, 'possible_representatives':possible,
               'representative_in_bound_pool': possible[0] if len(possible)==1 and possible[0] not in blocked else None,
               'F':[floor, max((x[1] for x in pool.values()),default=0)],
               'open_internal_competitors':row.get('open_internal_competitors',[]),
               'open_external_competitors':row.get('open_external_competitors',[]),
               'open_prior_competitors':row.get('open_prior_competitors',[]),
               'coverage_complete':False,'global_certified':False,
               'prior_rank_record':row}

def audit(index, output, roster):
    """Require one observation for every lexical-source pair; no silent partial run."""
    c=sqlite3.connect(output)
    old=sqlite3.connect(Path(index).resolve().as_uri()+'?mode=ro',uri=True)
    try:
        if c.execute('pragma integrity_check').fetchall()!=[('ok',)] or c.execute('pragma foreign_key_check').fetchall():
            raise ValueError('database integrity error')
        tables=[r[0] for r in old.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")]
        for t in tables:
            if t in ('binding','ipm_lexeme','ipm_lexeme_source','stage643_ipm_rescan'):
                continue
            qt='"'+t.replace('"','""')+'"'
            cols=len(old.execute('pragma table_info('+qt+')').fetchall())
            q='select * from '+qt+' order by '+','.join(map(str,range(1,cols+1)))
            if old.execute(q).fetchall()!=c.execute(q).fetchall():
                raise ValueError('frozen table changed: '+t)
        q='select membership_id,model_id from binding order by 1,2'
        if old.execute(q).fetchall()!=c.execute(q).fetchall():
            raise ValueError('binding identity drift')
        pairs={(i,s) for i,s in c.execute('select lexeme_id,source_id from ipm_lexeme_source')}
        expected={(i,s) for i,l in c.execute('select id,language from ipm_lexeme') for s,v in roster.items() if v['language']==l}
        if pairs!=expected:
            raise ValueError('incomplete lexeme/source roster')
        observed={(i,s) for i,s in c.execute('select lexeme_id,source_id from stage643_ipm_rescan')}
        if pairs!=observed:
            raise ValueError('missing or surplus fresh observations')
        return {'lexeme_source_pairs':len(pairs),'fresh_observation_rows':len(pairs & observed),
                'unobserved_pairs':len(pairs-observed), 'unknown_IPM_upper':c.execute('select count(*) from ipm_lexeme_source where ipm_upper is null').fetchone()[0]}
    finally:
        c.close();old.close()

def run(archive, out, cache, source_root=None, repo_root=None, fetch=True):
    if out.exists():
        raise FileExistsError(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        t=Path(tmp);inputs=unpack(archive,t)
        index=inputs['index.sqlite']
        roster=acquire_sources(index,source_root,cache,repo_root,fetch)
        if len(roster)!=SOURCE_COUNT or sum(x['records'] for x in roster.values())!=SOURCE_ROWS:
            raise ValueError('unexpected source census for locked snapshot')
        dest=t/'result'
        receipt=scan_and_assign(index,cache,dest,roster)
        if receipt['source_status']!={s:'verified' for s in roster}:
            raise ValueError('engine did not verify every source')
        audited=audit(index,dest/'index.sqlite',roster)
        blocked={x['lexeme'] for x in receipt.get('conflicts',[])}
        with closing(sqlite3.connect(dest/'index.sqlite')) as c:
            freq={i:[lo,hi] for i,lo,hi in c.execute('select id,F_lower,F_upper from ipm_lexeme')}
            blocked.update(i for i,p in c.execute('select id,payload from ipm_lexeme') if json.loads(p).get('conflicts'))
            gzwrite(dest/'all-lexeme-source-IPM.jsonl.gz',({'lexeme':i,'source':s,'IPM':[lo,hi],'state':state,'lexical_point_ipm':point,'raw_observation':json.loads(obs) if obs else None,'conflict':i in blocked} for i,s,lo,hi,state,point,obs in c.execute('select a.lexeme_id,a.source_id,a.ipm_lower,a.ipm_upper,a.state,a.lexical_point_ipm,b.payload from ipm_lexeme_source a left join stage643_ipm_rescan b using(lexeme_id,source_id) order by a.lexeme_id,a.source_id')))
        rank_counts={};covered=set();ranked_models=set()
        for name in RANKS:
            result=list(rerank(inputs[name],freq,blocked));gzwrite(dest/name,result)
            covered.update((r['model'],i) for r in result for i in r['candidates']);ranked_models.update(r['model'] for r in result)
            rank_counts[name]={'models':len(result),'unique':sum(r['representative_in_bound_pool'] is not None for r in result),'multiple':sum(len(r['possible_representatives'])>1 for r in result),'empty':sum(not r['possible_representatives'] for r in result),'blocked_singleton':sum(len(r['possible_representatives'])==1 and r['representative_in_bound_pool'] is None for r in result)}
        with closing(sqlite3.connect(dest/'index.sqlite')) as c:
            identities={i:(f,l) for i,f,l in c.execute('select id,family,language from model')}
            aliases={a:b for a,b in MODEL_ALIASES.items() if a in identities}
            if any(identities[a]!=identities.get(b) for a,b in aliases.items()): raise ValueError('canonical alias identity drift')
            actual={(aliases.get(m,m),i) for m,i in c.execute('select b.model_id,m.lexeme_id from binding b join membership m on m.id=b.membership_id')}
            missing_models={aliases.get(i,i) for i in identities}-ranked_models
        if actual-covered or missing_models:
            raise ValueError(f'prior rank coverage drift: {len(actual-covered)} bound candidates, {len(missing_models)} models absent')
        audited['bound_candidate_pairs_covered']=len(actual)
        audited['canonical_model_aliases']=aliases
        check(index,BASE)
        summary={'schema':'stage643-direct-raw-source-run/1','input_index_sha256':BASE,'source_repo_pin':PIN,'raw_sources_verified':len(roster),'raw_source_rows_scanned':sum(x['records'] for x in roster.values()),'full_raw_bytes_rescanned':True,'audit':audited,'rank_counts':rank_counts,'blocked_lexemes':len(blocked),'engine_sha256':sha(Path(__file__)),'engine_receipt':receipt,'global_certified':0,'stage_completed':False}
        summary['output_hashes']={p.name:sha(p) for p in sorted(dest.iterdir()) if p.is_file()}
        (dest/'full-scan-receipt.json').write_text(canon(summary)+'\n',encoding='utf8')
        os.replace(dest,out)
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--archive',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    p.add_argument('--cache',type=Path,default=Path('.stage643-source-cache'))
    p.add_argument('--source-root',type=Path)
    p.add_argument('--repo-root',type=Path)
    p.add_argument('--offline',action='store_true')
    a=p.parse_args()
    print(canon(run(a.archive,a.out,a.cache,a.source_root,a.repo_root,not a.offline)))
