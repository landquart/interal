#!/usr/bin/env python3
"""Correct stale frequency metadata after source-bound revisions.

The reconstruction contract defines typed_frequency as complete finite
source coverage. It is not a statement that every lexical sense is typed
or that all source intervals are points. Keep historical snapshots and
current rank adjudications; the numerical source intervals and F values
do not change. Use the same rule for future versioned migrations.
"""
import argparse,collections as C,decimal as D,gzip,hashlib,json,math,shutil,sqlite3,sys
from fractions import Fraction
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,recalc,RANKS,logical_hash
POOL='stage643_current_recorded_pool'
LEDGER='stage643_ipm_profile_metadata_correction_d333'
REV='d333-consistent-current-frequency-profile'
PARENTS={
'D331':('8cfd5de6d9a13ef42af92134f290ae15ef99a6bd81b6c6cb396f5488aa8dcea5','stage643_ipm_complete_native_eligible_d331',set()),
'D332':('330ec13fc7d0f5b09bc7bf12e5ab9dbf87566ed288cdc10dd55513fb4b1b2907','stage643_ipm_contextual_leipzig_d332',{'ipm_source','stage643_source_revisions_d332','stage643_rank_history_d332'})
}
WEIGHTS={'subtitles':Fraction(3,10),'normative':Fraction(3,10),'web':Fraction(3,10),'mixed':Fraction(1,10)}
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def write(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def outwards(x,upper):
    if x is None:return None
    if not x:return 0.
    f=float(x);b=Fraction(f)
    if upper and b<x:return math.nextafter(f,math.inf)
    if not upper and b>x:return math.nextafter(f,-math.inf)
    return f
def metadata(cfg,values):
    need(cfg and set(cfg)==set(values),'source roster')
    group=C.defaultdict(list)
    for s,(lo,hi) in sorted(values.items()):
        need(math.isfinite(lo) and lo>=0 and (hi is None or math.isfinite(hi) and hi>=lo),'source interval')
        group[cfg[s]['category']].append((lo,hi))
    total=sum(WEIGHTS[k] for k in group)
    wlo=Fraction(0);whi=Fraction(0)
    for k,ivs in group.items():
        w=WEIGHTS[k]/total
        wlo+=w*sum(Fraction(x[0]) for x in ivs)/len(ivs)
        whi=None if whi is None or any(x[1] is None for x in ivs) else whi+w*sum(Fraction(x[1]) for x in ivs)/len(ivs)
    return dict(typed_frequency=all(v[1] is not None for v in values.values()),
                source_bounds_complete=all(v[1] is not None for v in values.values()),
                weighted_IPM=[outwards(wlo,False),outwards(whi,True)],
                source_counts={k:len(v) for k,v in sorted(group.items())})
def equivalent(a,b):
    if a is None or b is None:return a is b
    if isinstance(a,(list,tuple)) and isinstance(b,(list,tuple)):
        return len(a)==len(b) and all(equivalent(x,y) for x,y in zip(a,b))
    if type(a) is bool or type(b) is bool:return type(a) is type(b) and a==b
    if isinstance(a,dict) and isinstance(b,dict):return set(a)==set(b) and all(equivalent(a[k],b[k]) for k in a)
    if isinstance(a,(float,int)) and isinstance(b,(float,int)):return abs(a-b)<=1e-10
    return a==b
def refresh(payload,meta,cats,values,F):
    p=json.loads(payload)
    # The canonical numerical F is retained, independently replayed.
    need(equivalent(p['F'],F),'stored F disagreement')
    need(equivalent(p['IPM'],values),'stored source values disagreement')
    cc=p['categories']
    need(set(cc)==set(cats),'category roster')
    for k,v in cats.items():
        for field in ('mean_IPM','F','weight'):
            need(equivalent(cc[k][field],v[field]),'category calculation disagreement')
        cc[k]['source_count']=meta['source_counts'][k]
    p.update(typed_frequency=meta['typed_frequency'],source_bounds_complete=meta['source_bounds_complete'],
             weighted_IPM=meta['weighted_IPM'],categories=cc)
    return p
def run(a):
    parent=json.loads(a.parent.read_bytes());label=parent['checkpoint'];pin,oldledger,extra=PARENTS[label]
    need(parent['logical_sha256']==pin and parent['physical_sha256']==sha(a.base),'immutable parent')
    oldtables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',POOL,*RANKS,oldledger,'model'}|extra
    a.out.mkdir(parents=True,exist_ok=False);target=a.out/f'{label}-D333.sqlite'
    shutil.copyfile(a.base,target);stats=C.Counter();history=[];freq={};counts=C.defaultdict(C.Counter)
    with sqlite3.connect(target.resolve().as_uri(),uri=True) as db:
        db.execute('pragma foreign_keys=on')
        db.execute('attach database ? as orig',(a.base.resolve().as_uri()+'?mode=ro&immutable=1',))
        need(logical_hash(db,oldtables)==pin,'parent logical lock')
        cfg={s:dict(language=l,category=k) for s,l,k in db.execute('SELECT id,language,category FROM ipm_source')}
        vals=C.defaultdict(dict)
        for i,s,lo,hi in db.execute('SELECT lexeme_id,source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source'):
            vals[i][s]=[lo,hi]
        need(len(cfg)==23 and len(vals)==14440 and sum(map(len,vals.values()))==56650,'fixed roster')
        db.execute(f'CREATE TABLE {LEDGER}(lexeme_id TEXT PRIMARY KEY,payload TEXT NOT NULL,FOREIGN KEY(lexeme_id) REFERENCES ipm_lexeme(id)) WITHOUT ROWID')
        for i,l,w,lo,hi,p0 in db.execute('SELECT id,language,word,F_lower,F_upper,payload FROM orig.ipm_lexeme ORDER BY id'):
            cfg0={s:v for s,v in cfg.items() if v['language']==l};vv=vals[i]
            F,cats=recalc(cfg0,vv)
            need(equivalent([lo,hi],F),'independent canonical F replay')
            m=metadata(cfg0,vv)
            pp=json.loads(p0)
            r0,=db.execute('SELECT payload FROM orig.stage643_frequency_replay WHERE lexeme_id=?',(i,)).fetchone()
            rp=json.loads(r0)
            pn=refresh(p0,m,cats,vv,[lo,hi]);rn=refresh(r0,m,cats,vv,[lo,hi])
            freq[i]=m['typed_frequency']
            for field in ('typed_frequency','source_bounds_complete','weighted_IPM'):
                if not equivalent(pp.get(field),pn[field]):
                    stats['lexeme_'+field+'_corrected']+=1;counts[l][field]+=1
                if not equivalent(rp.get(field),rn[field]):stats['replay_'+field+'_corrected']+=1
            if J(pn)!=p0 or J(rn)!=r0:
                x=dict(lexeme=i,language=l,word=w,previous_lexeme={k:pp.get(k) for k in ('typed_frequency','source_bounds_complete','weighted_IPM','categories')},
                       previous_replay={k:rp.get(k) for k in ('typed_frequency','source_bounds_complete','weighted_IPM','categories')},
                       current=m,F=[lo,hi],source_intervals_unchanged=True,revision=REV)
                db.execute(f'INSERT INTO {LEDGER} VALUES (?,?)',(i,J(x)));history.append(x)
                db.execute('UPDATE ipm_lexeme SET payload=? WHERE id=?',(J(pn),i))
                db.execute('UPDATE stage643_frequency_replay SET payload=? WHERE lexeme_id=?',(J(rn),i))
                stats['profiles_updated']+=1
        scope=dict(db.execute('SELECT id,lexeme_id FROM membership'))
        for s,i in db.execute('SELECT id,lexeme_id FROM ipm_scope'):
            need(s not in scope or scope[s]==i,'scope identity');scope[s]=i
        for sid,typed in db.execute('SELECT membership_id,typed_frequency FROM orig.binding'):
            new=int(freq[scope[sid]])
            if new!=typed:
                db.execute('UPDATE binding SET typed_frequency=? WHERE membership_id=?',(new,sid));stats['binding_flags_corrected']+=1
        for tab in RANKS:
            for model,p0 in db.execute(f'SELECT model,payload FROM orig.{tab}'):
                p=json.loads(p0);changed=False
                for x in p['documented_candidates']:
                    new=freq[x['lexeme']]
                    if not equivalent(x.get('typed_frequency'),new):x['typed_frequency']=new;changed=True;stats[tab+'_candidate_flags_corrected']+=1
                if changed:
                    db.execute(f'UPDATE {tab} SET payload=? WHERE model=?',(J(p),model));stats[tab+'_rows_corrected']+=1
        db.commit()
        mutable={'ipm_lexeme','stage643_frequency_replay','binding',*RANKS,LEDGER}
        # Verify exact original source data, rank decisions, model evidence,
        # and all other original tables, not merely aggregate counters.
        for t, in db.execute("SELECT name FROM orig.sqlite_master WHERE type='table' ORDER BY name"):
            if t not in mutable:
                for x,y in [('main','orig'),('orig','main')]:
                    need(db.execute(f'SELECT 1 FROM (SELECT * FROM {x}."{t}" EXCEPT SELECT * FROM {y}."{t}") LIMIT 1').fetchone() is None,'unrelated data drift '+t)
        for i,l,lo,hi,p0 in db.execute('SELECT id,language,F_lower,F_upper,payload FROM main.ipm_lexeme'):
            a0=db.execute('SELECT F_lower,F_upper FROM orig.ipm_lexeme WHERE id=?',(i,)).fetchone()
            need(a0==(lo,hi),'canonical numeric F changed')
            v=vals[i];p=json.loads(p0);r=json.loads(db.execute('SELECT payload FROM main.stage643_frequency_replay WHERE lexeme_id=?',(i,)).fetchone()[0])
            m=metadata({s:x for s,x in cfg.items() if x['language']==l},v)
            for x in (p,r):
                for k in ('typed_frequency','source_bounds_complete','weighted_IPM'):need(equivalent(x[k],m[k]),'canonical metadata replay '+k)
        for t in RANKS:
            for m,p,q in db.execute(f'SELECT o.model,o.payload,n.payload FROM orig.{t} o JOIN main.{t} n USING(model)'):
                x,y=json.loads(p),json.loads(q)
                for z in x['documented_candidates']:z.pop('typed_frequency',None)
                for z in y['documented_candidates']:
                    need(z.pop('typed_frequency')==freq[z['lexeme']],'rank candidate current flag')
                need(x==y,'rank proof changed')
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'database integrity')
        points=db.execute('SELECT count(*) FROM ipm_lexeme_source WHERE lexical_point_ipm IS NOT NULL').fetchone()[0]
        unknown=db.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
        digest=logical_hash(db,mutable)
        strict={t:db.execute(f'SELECT count(*) FROM {POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
    with (a.out/'metadata-delta.jsonl.gz').open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for x in history:g.write((J(x)+'\n').encode())
    out=dict(checkpoint=label+'-D333',parent_checkpoint=label,parent_logical_sha256=pin,physical_sha256=sha(target),logical_sha256=digest,
             source_pairs=56650,lexemes=14440,source_points=points,unknown_upper=unknown,
             metadata_statistics=dict(stats),language_corrections={l:dict(v) for l,v in sorted(counts.items())},
             complete_frequency_profiles=sum(freq.values()),scoped_winner_totals=strict,source_intervals_changed=0,numerical_F_changed=0,
             prior_rank_decisions_preserved=True,methodology_unchanged=True,production_changed=False,global_certified=False,complete=False,
             experimental_contextual_source=(label=='D332'),integrity_check='ok',foreign_key_check='ok')
    write(a.out/'parent.json',out);print('D333_SUMMARY',J(out),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
