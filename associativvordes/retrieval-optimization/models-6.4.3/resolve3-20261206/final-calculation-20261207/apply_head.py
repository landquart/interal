#!/usr/bin/env python3
"""Apply exact-locator original POS proofs; all earlier evidence retained."""
import argparse,collections as C,itertools,json,os,sqlite3,tempfile
from pathlib import Path
from full_scan import sha,check,canon,gzread,gzwrite,meet,recalc
from resolve_head_ipm import require,rank_update,TABLES
from recorded_pool import classify
PINS={'less': ('8b29638859a54b075fd56fb6d8e15f8e4df042b9b18c704a0d6ee9e1ea92a5f8', '21620a9c20b389422f940f77cd0feffaf11dc045306d42fcbfcbe33f93adfb79'), 'cond': ('7b9f06a3ee0b8702f7cf61280cbf56c28f3e6dfe0994e6d381e53a97cb3d890c', '3ad7fe583787ef64b1f74d292a15efd47b1edf3f03205e83b40c137302d011d9')}
PROOFS={'less': 'f0952d292b5a8845d1a4e136fe537654f9e54c067091363c38fc9780143f9864', 'cond': 'c8df8e32e7798b0f3c27737df8e95990e65cb45a8cfb1c2345ae74786e9675e2'}
def proposals(folders,pin):
 r={};src={}
 lane=next(k for k,v in PINS.items() if v[0]==pin);digest=PROOFS[lane]
 for f in folders:
  p=json.loads((f/'receipt.json').read_text());require(p['input_sha256']==pin and p['proof_sha256']==digest,'proof input');check(f/'proofs.jsonl.gz',digest)
  for x in gzread(f/'proofs.jsonl.gz'):
   k=x['lexeme'],x['source'];require(k not in r and not x['sense_IPM_certified'] and x['lexical_point'] and x['scope']=='locked_unique_lexical_head_aggregate_not_sense_or_token_context','proof scope');r[k]=x
  require(len(r)==p['proofs'],'proof count');src['archive_head']=p
 return r,src

def run(base,external,folders,out,lane):
 PIN,EXT=PINS[lane]
 check(base,PIN);check(external,EXT);require(not out.exists(),'output exists');out.parent.mkdir(exist_ok=True,parents=True);p,src=proposals(folders,PIN)
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');cfg={s:json.loads(v)['lock'] for s,v in a.execute('select id,payload from ipm_source')};bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}};byid=C.defaultdict(list);counts=C.Counter();held=[];applied=[];freq={};ipms={}
  for (i,s),x in p.items():byid[i].append(x)
  c.execute('create table stage643_archive_head_bound(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,l,w,lo,hi,p0 in a.execute('select id,language,word,F_lower,F_upper,payload from ipm_lexeme order by id'):
   v=json.loads(p0);ipm=dict(v['IPM']);new=[]
   if i in byid:
    try:
     require(not v.get('conflicts'),'prior conflict')
     for q in sorted(byid[i],key=lambda x:x['source']):
      s=q['source'];require(q['word']==w and q['language']==l and q['source_sha256']==cfg[s]['sha256'],'source scope');require(ipm[s]==q['prior_IPM'],'prior interval');z=meet(ipm[s],q['IPM']);require(z!=ipm[s],'no change');pt=a.execute('select lexical_point_ipm from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0];require(pt is None,'prior point');require(all(a.execute('select lexeme_id from membership where id=?',(scope,)).fetchone()==(i,) for scope,_ in q['scope_proofs']),'membership scope');require(not q['lexical_point'] or z[0]==z[1],'point interval');new.append({**q,'IPM':z});ipm[s]=z
     f,cats=recalc(bylang[l],ipm);final=meet(f,[lo,hi]);
     for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
    except ValueError as exc:
     held.append(dict(lexeme=i,reason=str(exc),proposals=byid[i]));new=[];ipm=dict(v['IPM'])
    if new:
     for q in new:
      s=q['source'];z=q['IPM'];pt=z[0] if q['lexical_point'] else None;v['typed_frequency']=bool(v['typed_frequency'] or pt is not None);ev=json.loads(a.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);ev.setdefault('proofs',[]).append(q);v.setdefault('source_evidence',[]).append(q);c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*z,pt,'archive_head_lexical_point' if pt is not None else 'archive_head_upper',canon(ev),i,s));c.execute('insert into stage643_archive_head_bound values(?,?,?)',(i,s,canon(q)));applied.append(q);counts[s]+=1
     v.update(IPM=ipm,source_F=f,categories=cats,F=final);c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id in (select id from membership where lexeme_id=?)',(*final,int(v['typed_frequency']),i));rp=json.loads(a.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(IPM=ipm,source_F=f,categories=cats,F=final,typed_frequency=v['typed_frequency']);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i));lo,hi=final
   freq[i]=([lo,hi],bool(v['typed_frequency']));ipms[i]=ipm
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)');c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  ex={(x['language'],x['word']):x for x in gzread(external)};require(len(ex)==5897,'external roster');internal=dict(c.execute('select m.id,l.F_upper from membership m join ipm_lexeme l on m.lexeme_id=l.id'));ledger=[];stats={};gains=[];overlap=C.Counter()
  c.execute('create table stage643_archive_head_disposition(rank_table text,model text,payload text not null,primary key(rank_table,model)) without rowid')
  for tab,name in TABLES.items():
   cnt=C.Counter();rr=[]
   for mid,p0 in a.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p0),freq);pr=classify(r,ex,internal);winner=r['documented_representative'];poss=r['possible_documented_representatives'];strict=pr['strict_recorded_representative'];oldstrict=r['strict_representative_within_documented_and_recorded_residual_pool'];require(not oldstrict or oldstrict==strict,'strict regression');r.update(strict_representative_within_documented_and_recorded_residual_pool=strict,current_recorded_pool_status=pr['status']);cnt[pr['status']]+=1;cnt['new_documented_winners']+=bool(winner and not prev);cnt['new_recorded_winners']+=bool(strict and not oldstrict);cnt['eliminated_documented_candidates']+=len(oldposs)-len(poss)
    if winner and not prev:gains.append(dict(table=tab,model=mid,lexeme=winner,F=freq[winner][0]))
    unresolved=[dict(lexeme=i,F=freq[i][0],IPM=ipms[i]) for i in poss] if not winner else []
    if tab=='stage643_model_rank' and len(poss)>1:overlap['unknown_upper' if any(z[1] is None for i in poss for z in ipms[i].values()) else 'finite_overlap']+=1
    z={**pr,'rank_table':tab,'unresolved_documented_source_intervals':unresolved,'projection':lane};ledger.append(z);c.execute('insert into stage643_archive_head_disposition values(?,?,?)',(tab,mid,canon(z)));c.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(pr),tab,mid));c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid));rr.append(r)
   stats[tab]=dict(cnt);gzwrite(d/name,rr)
  gzwrite(d/'model-dispositions.jsonl.gz',ledger);gzwrite(d/'applied-IPM-bounds.jsonl.gz',applied);gzwrite(d/'held-conflicts.jsonl.gz',held);gzwrite(d/'new-representatives.jsonl.gz',gains);c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model','stage643_current_recorded_pool',*TABLES};frozen=0
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in mutable:continue
   n=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,n+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t);frozen+=1
  require(a.execute('select membership_id,model_id from binding order by 1').fetchall()==c.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift');require(a.execute('select lexeme_id,source_id,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall()==c.execute('select lexeme_id,source_id,observed_spelling_ipm from ipm_lexeme_source order by 1,2').fetchall(),'raw observation drift');n=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null) from ipm_lexeme_source').fetchone();a.close();c.close();check(base,PIN);r=dict(schema='stage643-archive-head-replay/1',input_index_sha256=PIN,external_input_sha256=EXT,sources=src,source_changes=dict(counts),changed_source_pairs=len(applied),held_conflicts=len(held),rank_counts=stats,overlap_reasons=dict(overlap),frequency_counts=dict(zip(['pairs','unknown_upper','lexical_points'],n)),model_dispositions=len(ledger),frozen_tables=frozen,production_changed=False,global_certified=0,stage_completed=False,projection=lane,new_points=sum(x['lexical_point'] for x in applied),output_hashes={p.name:sha(p) for p in sorted(d.iterdir())});(d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--external',type=Path,required=True);p.add_argument('--proofs',nargs='+',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--lane',choices=PINS,required=True);a=p.parse_args();print(canon(run(a.index,a.external,a.proofs,a.out,a.lane)))
