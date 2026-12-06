#!/usr/bin/env python3
"""Derive IPM bounds from existing F constraints and prioritize actual rank-changing evidence.
The optimistic evidence frontier is a planning calculation, never a frequency assignment.
"""
import argparse,collections as C,itertools,json,math,sqlite3
from pathlib import Path
from full_scan import canon,recalc,sha,gzwrite,gzread,meet
from resolve_head_ipm import TABLES,require
from recorded_pool import classify
EPS=1e-9

def project(ipm,cfg,F):
    _,cats=recalc(cfg,ipm);out={s:list(v) for s,v in ipm.items()}
    for s,iv in sorted(ipm.items()):
        cat=cfg[s]['category'];w=cats[cat]['weight'];other=[v for k,v in cats.items() if k!=cat];ss=[q for q in ipm if cfg[q]['category']==cat and q!=s];n=len(ss)+1
        u=(F[1]+EPS-math.fsum(v['weight']*v['F'][0] for v in other))/w
        l=(F[0]-EPS-math.fsum(v['weight']*v['F'][1] for v in other))/w
        if 0<=u<100:
            h=math.ceil(max(0,n*math.expm1(u*math.log(301)/100)-math.fsum(ipm[q][0] for q in ss))*1e6)/1e6
            out[s][1]=h if iv[1] is None else min(iv[1],h)
        if 0<l<=100 and all(ipm[q][1] is not None for q in ss):
            v=math.floor(max(0,n*math.expm1(l*math.log(301)/100)-math.fsum(ipm[q][1] for q in ss))*1e6)/1e6
            out[s][0]=max(iv[0],v)
        require(out[s][1] is None or out[s][0]<=out[s][1],'infeasible source constraint')
    return out

def frontier(ipm,cfg,F,side):
    keys=sorted(s for s,(l,u) in ipm.items() if l!=u);res=[]
    for n in range(len(keys)+1):
        opts=[]
        for subset in itertools.combinations(keys,n):
            b={s:list(z) for s,z in ipm.items()}
            for s in subset:
                lo,hi=b[s];v=lo if side=='lower' else hi if hi is not None else max(lo,300*sum(v['category']==cfg[s]['category'] for v in cfg.values()))
                b[s]=[v,v]
            lo,hi=recalc(cfg,b)[0];f=max(F[0],min(F[1],lo)) if side=='raise' else min(F[1],max(F[0],hi));opts.append((f,subset))
        f,ss=min(opts,key=lambda x:(-x[0] if side=='raise' else x[0],x[1]));res.append({'pairs':n,'F':f,'sources':list(ss)})
    return res

def threshold(ipm,cfg,F,s,target,side):
    _,cats=recalc(cfg,ipm);cat=cfg[s]['category'];w=cats[cat]['weight'];others=[v for k,v in cats.items() if k!=cat];ss=[q for q in ipm if cfg[q]['category']==cat and q!=s];n=len(ss)+1;lo,hi=ipm[s]
    if side=='raise':
        if F[1]<=target or F[0]>target:return None
        q=(target+EPS-math.fsum(v['weight']*v['F'][0] for v in others))/w
        if q>=100:return None
        val=math.ceil(max(0,n*math.expm1(max(0,q)*math.log(301)/100)-math.fsum(ipm[t][0] for t in ss))*1e6)/1e6
        if val<=lo or (hi is not None and val>hi):return None
        b={t:list(z) for t,z in ipm.items()};b[s][0]=val
        return val if max(F[0],recalc(cfg,b)[0][0])>target else None
    if F[0]>=target or F[1]<target or any(ipm[t][1] is None for t in ss):return None
    q=(target-EPS-math.fsum(v['weight']*v['F'][1] for v in others))/w
    if q<=0 or q>=100:return None
    val=math.floor((n*math.expm1(q*math.log(301)/100)-math.fsum(ipm[t][1] for t in ss))*1e6)/1e6
    if val<lo or (hi is not None and val>=hi):return None
    b={t:list(z) for t,z in ipm.items()};b[s][1]=val
    return val if min(F[1],recalc(cfg,b)[0][1])<target else None

def plan_model(pool,frontiers):
    if not pool:return {'minimum_pairs_optimistic':None,'reason':'no_confirmed_candidate','plans':[]}
    floor=max(v[0] for v in pool.values());poss=sorted(i for i,v in pool.items() if v[1]>=floor)
    if len(poss)==1:return {'minimum_pairs_optimistic':0,'reason':'unique_documented','plans':[]}
    plans=[]
    for i in poss:
        opts=[]
        for win in frontiers[i]['raise']:
            low=win['F'];req=[{'lexeme':i,'direction':'raise_lower',**win}];cost=win['pairs'];ok=True
            for j in poss:
                if j==i:continue
                best=next((x for x in frontiers[j]['lower'] if low>x['F']+EPS),None)
                if best is None:ok=False;break
                cost+=best['pairs'];req.append({'lexeme':j,'direction':'lower_upper',**best})
            if ok:opts.append((cost,req))
        if opts:
            cost,req=min(opts,key=lambda x:(x[0],canon(x[1])));plans.append({'candidate':i,'pairs':cost,'requirements':req})
    plans.sort(key=lambda x:(x['pairs'],x['candidate']))
    return {'minimum_pairs_optimistic':plans[0]['pairs'] if plans else None,'reason':'optimistic_proof_frontier' if plans else 'strict_choice_impossible_even_at_envelope_extrema','plans':plans}

def run(base,external,out):
    out.mkdir(exist_ok=False,parents=True);orig=sha(base);extsha=sha(external)
    a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(out/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');cfg={s:json.loads(p)['lock'] for s,p in a.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};updates=[];freq={};ipms={};ident={};counts=C.Counter();held=[]
    c.execute('create table stage643_F_implied_IPM_bound(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
    for i,l,w,lo,hi,p in a.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'):
        v=json.loads(p);ipm=v['IPM'];F=[lo,hi];ident[i]=(l,w);z=ipm
        if not v.get('conflicts'):
            try:
                z=project(ipm,bylang[l],F);f,cats=recalc(bylang[l],z);newF=meet(f,F)
                require(max(abs(x-y) for x,y in zip(newF,F))<1e-8,'F interval drift from coordinate projection')
            except ValueError as exc:held.append({'lexeme':i,'reason':str(exc)});z=ipm
        if z!=ipm:
            f,cats=recalc(bylang[l],z)
            for s,iv in sorted(z.items()):
                if iv==ipm[s]:continue
                old=ipm[s];pt=c.execute('select lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0];require(pt is None,'prior point drift');ev=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);q=dict(lexeme=i,language=l,word=w,source=s,source_sha256=cfg[s]['sha256'],prior_IPM=old,IPM=iv,F_constraint=F,prior_all_IPM=ipm,scope='logical consequence of existing F interval; not new observed IPM',sense_IPM_certified=False);ev.setdefault('proofs',[]).append(q);v.setdefault('source_evidence',[]).append(q);c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*iv,'bounded_by_existing_F_constraint',canon(ev),i,s));c.execute('insert into stage643_F_implied_IPM_bound values(?,?,?)',(i,s,canon(q)));updates.append(q);counts['new_finite']+=old[1] is None and iv[1] is not None;counts['lower_tightened']+=iv[0]>old[0];counts['upper_tightened']+=old[1]!=iv[1]
            v.update(IPM=z,source_F=f,categories=cats);c.execute('update ipm_lexeme set payload=? where id=?',(canon(v),i));rp=json.loads(c.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(IPM=z,source_F=f,categories=cats);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i));counts['changed_lexemes']+=1
        freq[i]=(F,bool(v['typed_frequency']));ipms[i]=z
    c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
    frontiers={};models=[];requests=C.defaultdict(list);stats=C.Counter();ex={(x['language'],x['word']):x for x in gzread(external)};internal={scope:freq[i][0][1] for scope,i in a.execute('select id,lexeme_id from membership')};scopeids=dict(a.execute('select id,lexeme_id from membership'));recstat=C.Counter()
    c.execute('create table stage643_targeted_evidence_plan(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
    for tab in TABLES:
        for mid,p in a.execute('select model,payload from '+tab+' order by model'):
            r=json.loads(p);pool={x['lexeme']:freq[x['lexeme']][0] for x in r['documented_candidates']};poss=r['possible_documented_representatives'];l=r['language'];cf=bylang[l];pr=classify(r,ex,internal);recstat[tab,pr['status']]+=1
            for i in poss:
                if len(poss)>1 and i not in frontiers:frontiers[i]={side:frontier(ipms[i],cf,freq[i][0],side) for side in ('raise','lower')}
            plan=plan_model(pool,frontiers);targets=[];floor=max((x[0] for x in pool.values()),default=0)
            if len(poss)>1:
                for i in poss:
                    high=max((v[1] for j,v in pool.items() if j!=i),default=0)
                    for s in sorted(ipms[i]):
                        for direction,target in [('raise',high),('lower',max(v[0] for j,v in pool.items() if j!=i))]:
                            q=threshold(ipms[i],cf,pool[i],s,target,direction)
                            if q is None:continue
                            v=dict(lexeme=i,word=ident[i][1],source=s,direction=direction,IPM_threshold=q,existing_IPM=ipms[i][s],F_target=target,effect='unique_documented_winner' if direction=='raise' or len(poss)==2 else 'eliminate_one_documented_candidate');targets.append(v)
                            if tab=='stage643_model_rank':requests[(i,s)].append({'model':mid,**v})
            external_targets=[];win=r['documented_representative']
            if win:
                for kind,ref,_,u in pr['unbounded_or_overlapping_recorded_competitors']:
                    if kind=='external':
                        x=ex[l,ref.split('\t',1)[0]];src=x['IPM'];iv=[0,u];identifier='external:'+l+':'+x['word']
                    elif kind=='internal' and ref in scopeids:
                        identifier=scopeids[ref];src=ipms[identifier];iv=[freq[identifier][0][0],u]
                    else:continue
                    if iv[0]>iv[1]:continue
                    for s in sorted(src):
                        q=threshold(src,cf,iv,s,floor,'lower')
                        if q is None:continue
                        v=dict(lexeme=identifier,word=ref,source=s,direction='lower',IPM_threshold=q,existing_IPM=src[s],F_target=floor,effect='eliminate_recorded_competitor');external_targets.append(v)
                        if tab=='stage643_model_rank':requests[(identifier,s)].append({'model':mid,**v})
            z=dict(rank_table=tab,model=mid,language=l,family=r['family'],status=pr['status'],documented_representative=win,strict_recorded_representative=pr['strict_recorded_representative'],possible_documented_representatives=poss,frequency_bounds=pool,proof_frontier=plan,one_source_targets=targets,recorded_targets=external_targets,recorded_competitor_blockers=pr['unbounded_or_overlapping_recorded_competitors'],coverage_recheck_required=r['new_or_changed_model_competitor_coverage_requires_recheck'],hypothetical_only=True,global_certified=False);models.append(z);c.execute('insert into stage643_targeted_evidence_plan values(?,?,?)',(tab,mid,canon(z)))
            if tab=='stage643_model_rank' and len(poss)>1:stats[str(plan['minimum_pairs_optimistic'])]+=1
    queries=[]
    for (i,s),v in requests.items():queries.append({'lexeme':i,'source':s,'word':v[0]['word'],'models':len({x['model'] for x in v}),'potential_direct_winners':len({x['model'] for x in v if x['effect']=='unique_documented_winner'}),'requirements':sorted(v,key=canon),'hypothetical_only':True})
    queries.sort(key=lambda x:(-x['potential_direct_winners'],-x['models'],x['source'],x['lexeme']))
    for name,rows in [('implied-IPM-bounds.jsonl.gz',updates),('held-conflicts.jsonl.gz',held),('model-evidence-plans.jsonl.gz',models),('prioritized-source-queries.jsonl.gz',queries)]:gzwrite(out/name,rows)
    c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');require(len(models)==7431 and len(freq)==14440,'census');require(sha(base)==orig,'input drift');mutable={'ipm_lexeme','ipm_lexeme_source','stage643_frequency_replay','stage643_membership_ipm'}
    for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
        if t in mutable:continue
        n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen drift '+t)
    n=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null) from ipm_lexeme_source').fetchone();a.close();c.close();rec=dict(schema='stage643-targeted-evidence-frontier/1',input_index_sha256=orig,input_external_sha256=extsha,implied_changes=dict(counts),changed_source_pairs=len(updates),held_conflicts=len(held),frequency_counts=dict(zip(['pairs','unknown_upper','lexical_points'],n)),model_dispositions=len(models),minimum_optimistic_evidence_pairs=dict(stats),rank_counts={t:{s:v for (t0,s),v in recstat.items() if t0==t} for t in TABLES},source_queries=len(queries),models_with_direct_winner_query=len({x['model'] for v in requests.values() for x in v if x['effect']=='unique_documented_winner'}),source_query_counts=dict(C.Counter(x['source'] for x in queries)),stage_completed=False,production_changed=False,global_certified=0,output_hashes={p.name:sha(p) for p in sorted(out.iterdir())});(out/'receipt.json').write_text(canon(rec)+'\n');return rec
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.external,a.out)))
