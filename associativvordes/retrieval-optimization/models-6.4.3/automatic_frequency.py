#!/usr/bin/env python3
"""Mass IPM/F replay from source-locked lists; read-only 6.4.2/6.4.3 inputs.
Spelling totals do not certify lexical or sense frequency. All rank outputs are finite.
"""
import argparse, collections, gzip, hashlib, json, math, os, sqlite3, sys, tempfile
from pathlib import Path
WEIGHTS={'subtitles':.30,'normative':.30,'web':.30,'mixed':.10}
LEGACY_LOCK='d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'
LANGS={'en','de','fr','es','it','ru'}
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def check(p,h):
    if digest(p)!=h:raise ValueError('input lock mismatch: '+str(p))
def dbread(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def gzrows(p):
    with gzip.open(p,'rt',encoding='utf8') as f:return [json.loads(x) for x in f]
def interval(v,maximum=None):
    lo,hi=v
    def number(x):return isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x)
    if not number(lo) or lo<0 or (hi is not None and (not number(hi) or hi<lo)) or (maximum is not None and (hi is None or hi>maximum)):raise ValueError('bad interval')
    return [lo,hi]
def intersect(a,b):
    lo=max(a[0],b[0]);hi=min((x for x in (a[1],b[1]) if x is not None),default=None)
    return None if hi is not None and lo>hi else [lo,hi]
def score(x):return 100 if x is None else min(100,100*math.log1p(x)/math.log(301))
def recalc(src,obs):
    if not src or set(src)!=set(obs):raise ValueError('source-lock coverage mismatch')
    cats=collections.defaultdict(list)
    for i,v in obs.items():cats[src[i]['category']].append(interval(v))
    weight=math.fsum(WEIGHTS[k] for k in cats);out={}
    for k,v in sorted(cats.items()):
        means=[None if any(x[j] is None for x in v) else math.fsum(x[j] for x in v)/len(v) for j in (0,1)]
        out[k]={'mean_IPM':means,'F':list(map(score,means)),'weight':WEIGHTS[k]/weight}
    return [min(100,math.fsum(r['weight']*r['F'][j] for r in out.values())) for j in (0,1)],out
def p_bounds(F,A):
    f,a=interval(F,100),interval(A,100);return [f[0]*a[0]/100,f[1]*a[1]/100]
def top_five_bounds(scores):
    for v in scores.values():interval(v,100)
    return {i:{'P':v,'possible_top5':sum(q[0]>v[1] for j,q in scores.items() if i!=j)<5,'certain_in_finite_top5':sum(q[1]>=v[0] for j,q in scores.items() if i!=j)<5} for i,v in sorted(scores.items())}
def affix_frequency(src,selected):
    if not 1<=len(selected)<=5 or len({r['lexeme'] for r in selected})!=len(selected) or len({r['model'] for r in selected})!=len(selected):raise ValueError('duplicate or invalid affix sample')
    if any(r['membership']!='confirmed' or r['correspondence']!='admissible' or set(r['IPM'])!=set(src) for r in selected):raise ValueError('unapproved affix sample')
    for r in selected:
        for v in r['IPM'].values():interval(v)
    summed={s:[None if any(r['IPM'][s][j] is None for r in selected) else math.fsum(r['IPM'][s][j] for r in selected) for j in (0,1)] for s in src}
    return recalc(src,summed)
def load_lock(p,h):
    check(p,h);d=json.loads(p.read_text());src={}
    if d['unit']!='instances_per_million_words' or d['format']!='ranked-word-ipm-object':raise ValueError('unsupported source format')
    for r in d['sources']:
        i=r['id'];parts=Path(i).parts
        if i in src or r['language'] not in LANGS or r['category'] not in WEIGHTS or len(parts)!=2 or parts[0]!=r['language'] or parts[1] in ('.','..') or Path(i).is_absolute():raise ValueError('invalid source identity')
        if r['coverage'] not in ('full','truncated','unknown') or r.get('rawDuplicateKeys',0)!=0:raise ValueError('unvalidated source policy')
        if r.get('cutoffIpm') is not None:interval([0,r['cutoffIpm']])
        src[i]=r
    if {r['language'] for r in src.values()}!=LANGS:raise ValueError('missing control language')
    return src
def observation(src,word,matches,available,norm):
    exact=[x for x in matches if norm(x[1])==norm(word)];variants=[x for x in matches if norm(x[1])!=norm(word)]
    for rank,w,count in matches:
        if not rank.isdigit() or not isinstance(w,str):raise ValueError('bad source row')
        interval([count,count])
    value=math.fsum(x[2] for x in exact) if exact else None
    if not available:hi=None;state='source_unavailable'
    elif variants:hi=None;state='normalization_or_alias_not_closed'
    elif exact:hi=value;state='spelling_aggregate_not_lexeme'
    elif src['coverage']=='full':hi=0;state='full_list_absent'
    elif src['coverage']=='truncated':hi=src.get('cutoffIpm');state='truncated_absent'
    else:hi=None;state='coverage_unknown_absent'
    return {'IPM':[0,hi],'observed_exact_spelling_IPM':value,'exact_rows':exact,'variant_rows':variants,'state':state}
def scan(src,path,wanted,broad,cache,cached_reader,allow_missing):
    if not path.is_file():
        if not allow_missing:raise FileNotFoundError(path)
        return {},'unavailable'
    if path.stat().st_size!=src['bytes']:raise ValueError('source size mismatch: '+src['id'])
    if cache is not None:
        rows,hit=cached_reader(cache,path,src,wanted);return rows,'verified_cache_hit' if hit else 'verified_cache_build'
    raw=path.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=src['sha256']:raise ValueError('source hash mismatch: '+src['id'])
    data=json.loads(raw);del raw
    if len(data)!=src['records']:raise ValueError('source row count mismatch')
    found=collections.defaultdict(list)
    for rank,row in data.items():
        if not rank.isdigit() or len(row)!=1:raise ValueError('source row format')
        (w,n),=row.items();interval([n,n]);key=broad(w)
        if key in wanted:found[key].append((rank,w,n))
    return found,'verified_scan'
def lexical_profile(lex,l,w,raw,src,old,legacy,legacy_pins,extra):
    obs={i:list(r['IPM']) for i,r in raw.items()};conflicts=[];proofs=[];prior=[];typed=False
    def add(i,v,proof):
        nonlocal typed
        v=interval(v);z=intersect(obs[i],v);proofs.append(proof)
        if z is None:conflicts.append({'source':i,'previous':obs[i],'verified':v,'proof':proof})
        else:obs[i]=z;typed|=v[0]>0
    for scope,F,verified,lanes in old:
        if legacy:prior.append([scope,F]);typed|=verified
        for lane in lanes:
            if len({r['source'] for r in lane['source_intervals']})!=len(lane['source_intervals']):raise ValueError('duplicate verified source lane')
            for r in lane['source_intervals']:
                i=r['source']
                if i not in src or legacy_pins.get(i,{}).get('sha256')!=src[i]['sha256']:continue
                add(i,r['ipm'],{'scope':scope,'lane':lane['lane'],'source':i,'IPM':r['ipm'],'source_sha256':src[i]['sha256']})
    for r in extra:add(r['source'],r['IPM'],r)
    F,categories=recalc(src,obs);source_F=F[:]
    for scope,v in prior:
        z=intersect(F,v)
        if z is None:conflicts.append({'source':'legacy_F','previous':F,'verified':v,'scope':scope})
        else:F=z
    if conflicts:F=[0,100];typed=False
    return {'language':l,'word':w,'IPM':obs,'categories':categories,'source_F':source_F,'F':F,'typed_frequency':typed,'source_evidence':proofs,'legacy_F_constraints':prior,'conflicts':conflicts,'sense_IPM_certified':False}
def run(a):
    sys.path.insert(0,str(a.work));from replay_raw_ipm_sources import broad,norm
    from frequency_source_spelling_cache import wanted_source_rows
    from model_frequency_proof_gate import select
    check(a.base,a.base_sha);check(a.overlay,a.overlay_sha);src=load_lock(a.lock,a.lock_sha);legacy=a.lock_sha==LEGACY_LOCK
    pins=json.loads((a.work/'raw-frequency-replay-receipt.json').read_text())['listed_source_verification']
    check(a.frontier_receipt,a.frontier_receipt_sha);previous=json.loads(a.frontier_receipt.read_text())
    if previous['input_overlay_sha256']!=a.overlay_sha or previous['input_base_sha256']!=a.base_sha:raise ValueError('frontier receipt is for other inputs')
    check(a.pending,previous['output_hashes']['admitted-unbound-model-scopes.jsonl.gz']);outside_path=a.work/'cross-source-model-frontier-ranking.jsonl.gz';check(outside_path,previous['outside_source_sha256'])
    b,o=dbread(a.base),dbread(a.overlay);pending=gzrows(a.pending);outside={r['model']:r for r in gzrows(outside_path)}
    lexemes={};scopes={};modelrows=collections.defaultdict(list);old=collections.defaultdict(list);pools=collections.defaultdict(dict);mapped=set()
    def add(kind,i,lex,l,w):
        if not lex or l not in LANGS or not isinstance(w,str) or not w or (lex in lexemes and lexemes[lex]!=(l,w)):raise ValueError('lexical identity drift')
        lexemes[lex]=(l,w);key=(kind,i)
        if key in scopes and scopes[key]!=lex:raise ValueError('scope identity drift')
        scopes[key]=lex
    for i,lex,l,w in b.execute('SELECT id,lexeme_id,language,word FROM archival_diagnostic'):add('archive',i,lex,l,w)
    for i,lex,l,w in b.execute('SELECT id,lexeme_id,language,word FROM owner_confirmed_membership'):add('owner',i,lex,l,w)
    for i,lex,l,w in o.execute('SELECT m.id,m.lexeme_id,m.language,l.word FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id'):add('binding',i,lex,l,w)
    for i,p in o.execute('SELECT id,payload FROM intake_identity'):
        d=json.loads(p);add('fixed642',i,d['lexeme_id'],d['language'],d['word'])
    for i,lex,f,l,s,mid,lo,hi,t,p in o.execute('SELECT m.id,m.lexeme_id,m.family,m.language,m.sense_id,b.model_id,b.F_lower,b.F_upper,b.typed_frequency,m.payload FROM binding b JOIN membership m ON b.membership_id=m.id ORDER BY m.id'):
        modelrows[mid].append((i,lex,s));old[lex].append((i,interval([lo,hi],100),bool(t),json.loads(p).get('lexical_frequency_lanes',[])));mapped.add((f,l,lex,s))
    for r in pending:
        if ('binding',r['id']) in scopes:raise ValueError('stale pending frame')
        add('admitted_unbound',r['id'],r['lexeme'],r['language'],r['word']);pools[r['family'],r['language']][r['id']]=r
    for i,f,l,w,lex,s in b.execute('SELECT m.id,m.family_id,m.language,m.word,m.lexeme_id,m.sense_id FROM owner_confirmed_membership m JOIN owner_model_proposal p ON p.membership_id=m.id ORDER BY m.id'):
        if (f,l,lex,s) not in mapped and i not in pools[f,l]:pools[f,l][i]={'id':i,'lexeme':lex,'language':l,'word':w,'family':f,'F_upper':100,'authority':'owner_model_pending'}
    extra=collections.defaultdict(list);seen=set()
    if a.extra:
        if not a.extra_sha:raise ValueError('explicit lexical evidence requires lock')
        check(a.extra,a.extra_sha)
        for r in gzrows(a.extra):
            i=r['lexeme'];sid=r['source'];k=(i,sid,r['evidence_id'])
            if k in seen or lexemes.get(i)!=(r['language'],r['word']) or sid not in src or src[sid]['language']!=r['language'] or src[sid]['sha256']!=r['source_sha256'] or r['scope']!='verified_lexeme_not_sense' or not r['evidence_id']:raise ValueError('unverified lexical evidence identity')
            interval(r['IPM']);seen.add(k);extra[i].append(r)
    words=collections.defaultdict(set)
    for l,w in lexemes.values():words[l].add(w)
    for r in outside.values():
        for item in r['observed_outside_candidates']:
            for x in item['observations']:words[r['language']].add(x['word'])
    cfg={l:{i:r for i,r in src.items() if r['language']==l} for l in LANGS};spelling={};status={};stats=collections.Counter();ls=collections.defaultdict(collections.Counter)
    for l in sorted(LANGS):
        wanted={broad(w) for w in words[l]}
        for sid,s in sorted(cfg[l].items()):
            rows,state=scan(s,a.source_root/sid,wanted,broad,a.cache,wanted_source_rows,a.allow_missing)
            status[sid]={'status':state,'sha256':s['sha256'],'rows':s['records'] if state!='unavailable' else None}
            for w in sorted(words[l]):spelling.setdefault((l,w),{})[sid]=observation(s,w,sorted(rows.get(broad(w),[])),state!='unavailable',norm)
            print('source',sid,state,'targets',len(words[l]),flush=True)
    profiles={};spellF={}
    for (l,w),r in sorted(spelling.items()):
        spellF[l,w],_=recalc(cfg[l],{i:x['IPM'] for i,x in r.items()})
        for x in r.values():stats[x['state']]+=1
    for lex,(l,w) in sorted(lexemes.items()):
        q=lexical_profile(lex,l,w,spelling[l,w],cfg[l],old.get(lex,[]),legacy,pins,extra.get(lex,[]));profiles[lex]=q;t=ls[l]
        t['lexemes']+=1;t['positive_lexical_floor']+=q['F'][0]>0;t['point_F']+=q['F'][0]==q['F'][1];t['bounded_upper_F']+=q['F'][1]<100;t['conflicting_lexemes']+=bool(q['conflicts']);t['typed_lexemes']+=q['typed_frequency'];t['legacy_F_only']+=bool(q['legacy_F_constraints']) and not q['source_evidence'] and q['typed_frequency']
    ranks=[];queue=collections.defaultdict(set);all_bound={i for rows in modelrows.values() for i,_,_ in rows}
    for mid,f,l,p in o.execute('SELECT id,family,language,payload FROM model ORDER BY id'):
        m=json.loads(p);groups=collections.defaultdict(list)
        for i,lex,s in modelrows.get(mid,[]):groups[lex].append(i)
        cand=[dict(scope=lex,lexeme=lex,model=mid,F=profiles[lex]['F'],confirmed_membership=True,first_component_proven=True,exact_lexeme_frequency=profiles[lex]['typed_frequency'],excluded=False) for lex in sorted(groups)]
        proof=select(mid,cand,True);floor=max((x['F'][0] for x in cand if x['exact_lexeme_frequency']),default=0);op=[];bounded=[]
        for i,r in sorted(pools[f,l].items()):
            q=profiles[r['lexeme']];hi=q['F'][1]
            if legacy and not q['conflicts']:hi=min(hi,r.get('F_upper',100))
            (bounded if hi<floor else op).append(i)
            if hi>=floor:queue[i].add(mid)
        oo=[];ob=[];oe=[]
        for x in outside.get(mid,{}).get('observed_outside_candidates',[]):
            if x['every_observed_reading_is_excluded_from_this_model_only'] or x['every_observed_reading_is_grammatical_or_owner_excluded']:oe.append(x['key']);continue
            hi=max((spellF[l,z['word']][1] for z in x['observations']),default=100)
            if legacy:hi=min(hi,x['highest_observed_ceiling'])
            (ob if hi<floor else oo).append(x['key'])
        po=[];prior=m.get('prior_frontier') or {}
        for k in ('archive_open','newer_open','outside_open'):
            for r in prior.get(k,[]):
                if r.get('scope') in all_bound:continue
                if (r.get('upper_F',100) if legacy else 100)>=floor:po.append(r)
        winner=proof['representative_lexeme'];finite=winner if not op else None;captured=finite if not oo and not po and mid in outside else None;before=(m.get('working_representative') or {}).get('lexeme')
        row=dict(model=mid,family=f,language=l,documented_proof=proof,documented_winner=winner,admitted_finite_winner=finite,captured_finite_winner=captured,previous_working_winner=before,F_floor=floor,admitted_open=op,admitted_bounded=bounded,outside_open=oo,outside_bounded=ob,outside_excluded=oe,previous_open=po,global_certified=False)
        ranks.append(row);t=ls[l];t['models']+=1;t['active_models']+=bool(cand);t['documented_winners']+=bool(winner);t['admitted_finite_winners']+=bool(finite);t['captured_finite_winners']+=bool(captured);t['admitted_comparisons_bounded']+=len(bounded);t['admitted_comparisons_open']+=len(op);t['outside_comparisons_bounded']+=len(ob);t['outside_comparisons_open']+=len(oo);t['withdrawn_working']+=bool(before and before!=winner);t['new_working']+=bool(winner and before!=winner)
    if a.out.exists():raise FileExistsError(a.out)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.frequency-build-',dir=a.out.parent) as temp:
        tmp=Path(temp);db=sqlite3.connect(tmp/'frequency.sqlite');db.executescript('''PRAGMA foreign_keys=ON;
        CREATE TABLE source(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
        CREATE TABLE spelling(language TEXT,word TEXT,payload TEXT NOT NULL,PRIMARY KEY(language,word)) WITHOUT ROWID;
        CREATE TABLE lexeme(id TEXT PRIMARY KEY,language TEXT,word TEXT,F_lower REAL,F_upper REAL,typed INT,payload TEXT NOT NULL,FOREIGN KEY(language,word) REFERENCES spelling(language,word));
        CREATE TABLE scope(kind TEXT,id TEXT,lexeme TEXT REFERENCES lexeme(id),PRIMARY KEY(kind,id)) WITHOUT ROWID;
        CREATE TABLE model(id TEXT PRIMARY KEY,family TEXT,language TEXT,payload TEXT NOT NULL);
        CREATE TABLE pending(scope TEXT PRIMARY KEY,payload TEXT NOT NULL);
        CREATE INDEX lexeme_spelling ON lexeme(language,word);''')
        # Store source availability, not cache path/timing, in the canonical database.
        db.executemany('INSERT INTO source VALUES(?,?)',[(i,canon({'lock':src[i],'available':r['status']!='unavailable'})) for i,r in sorted(status.items())]);db.executemany('INSERT INTO spelling VALUES(?,?,?)',[(l,w,canon({'sources':r,'F_spelling_bound':spellF[l,w]})) for (l,w),r in sorted(spelling.items())]);db.executemany('INSERT INTO lexeme VALUES(?,?,?,?,?,?,?)',[(i,r['language'],r['word'],*r['F'],int(r['typed_frequency']),canon(r)) for i,r in sorted(profiles.items())]);db.executemany('INSERT INTO scope VALUES(?,?,?)',[(k,i,lex) for (k,i),lex in sorted(scopes.items())]);db.executemany('INSERT INTO model VALUES(?,?,?,?)',[(r['model'],r['family'],r['language'],canon(r)) for r in ranks]);db.executemany('INSERT INTO pending VALUES(?,?)',[(i,canon({**r,'updated_F_upper':profiles[r['lexeme']]['F'][1],'competitive_models':sorted(queue.get(i,[]))})) for _,pool in sorted(pools.items()) for i,r in sorted(pool.items())]);db.commit()
        if db.execute('PRAGMA integrity_check').fetchall()!=[('ok',)] or db.execute('PRAGMA foreign_key_check').fetchall():raise ValueError('output integrity')
        db.close();receipt=dict(schema='stage643-automatic-frequency/1',base_sha256=a.base_sha,overlay_sha256=a.overlay_sha,source_lock_sha256=a.lock_sha,frontier_receipt_sha256=a.frontier_receipt_sha,source_status=status,sources=len(src),raw_rows=sum(v['rows'] or 0 for v in status.values()),spelling_profiles=len(spelling),lexemes=len(lexemes),scope_links=len(scopes),bound_memberships=sum(map(len,modelrows.values())),unbound_admitted_scopes=len(pending),owner_additional_pending=sum(len(v) for v in pools.values())-len(pending),totals={k:sum(t[k] for t in ls.values()) for k in sorted(set().union(*(set(t) for t in ls.values())))},languages={l:dict(t) for l,t in sorted(ls.items())},observations=dict(stats),source_observation_count=sum(stats.values()),lexeme_source_observation_count=sum(len(r['IPM']) for r in profiles.values()),extra_evidence_sha256=a.extra_sha if a.extra else None,membership_changes=0,model_binding_changes=0,global_certified=0,production_changed=False,association_P_and_affix_sample_status='arithmetic implemented; verified association/complete sample required',database_sha256=digest(tmp/'frequency.sqlite'))
        (tmp/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,ensure_ascii=False,indent=2)+'\n');os.rename(tmp,a.out);print(json.dumps(receipt['totals'],indent=2),flush=True)
    b.close();o.close()
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('base','overlay','lock','source-root','work','pending','frontier-receipt','out'):p.add_argument('--'+k,type=Path,required=True)
    for k in ('base-sha','overlay-sha','lock-sha','frontier-receipt-sha'):p.add_argument('--'+k,required=True)
    p.add_argument('--cache',type=Path);p.add_argument('--allow-missing',action='store_true');p.add_argument('--extra',type=Path);p.add_argument('--extra-sha')
    run(p.parse_args())
