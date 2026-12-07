#!/usr/bin/env python3
"""Replay exact documentary role routing; never copy historical comparator/caps."""
import argparse,collections,gzip,hashlib,json,re,sqlite3
from pathlib import Path
TABLE='stage643_v129_displaced_child_documentary_roles'
V125='stage643_owner_postroot_batch_model_split'
V126=V125+'_history'
PACKET='986651d39af28338708c5ef55811e880092ad128742f4ab9bf0a11452319df1d'
H=lambda b:hashlib.sha256(b if isinstance(b,bytes) else b.encode()).hexdigest()
J=lambda v:json.dumps(v,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def req(v,m):
 if not v:raise ValueError(m)
def one(c,q,a=()):
 r=c.execute(q,a).fetchall();req(len(r)==1,f'wrong row multiplicity: {q}; {a!r}');return r[0]
def ident(s):
 req(isinstance(s,str) and re.fullmatch('[a-zA-Z0-9_]+',s),'unsafe identifier')
 return '"'+s+'"'
def load(root,p,lane,pin=PACKET):
 b=p.read_bytes();req(H(b)==pin,'wrong normalized route packet SHA')
 rr=[json.loads(l)for l in b.splitlines()]
 wanted=collections.defaultdict(dict)
 for x in rr:
  if x['lane']!=lane:continue
  for k in ('event_locus','old_rank_locus','current_confirmed_parent_locus','original_same_scope_proof_locus'):
   a=x[k];path=(root/a['file']).resolve()
   req(path.is_relative_to(root.resolve()) and type(a['line']) is int and a['line']>=1,'invalid source locator')
   key=path,a['file_sha256']; found=wanted[key].setdefault(a['line'],a['sha256'])
   req(found==a['sha256'],'contradictory locus digest')
 cache={}
 for (p0,h), locators in wanted.items():
  req(H(p0.read_bytes())==h,f'source artifact drift: {p0.name}')
  with (gzip.open(p0,'rb') if p0.suffix=='.gz' else p0.open('rb')) as f:
   pending=dict(locators)
   for i,z in enumerate(f,1):
    if i in pending:
     req(H(z)==pending.pop(i),'source row drift')
     cache[p0,i]=json.loads(z)
     if not pending:break
   req(not pending,'source row unavailable')
 def get(a):return cache[(root/a['file']).resolve(),a['line']]
 return pin,[(x,tuple(get(x[k])for k in ('event_locus','old_rank_locus','current_confirmed_parent_locus','original_same_scope_proof_locus')))for x in rr if x['lane']==lane]
def verify(c,lane,pin,rr):
 out={}
 for x,(event,old_rank,parent,proof) in rr:
  old=x['legacy_model'];child=x['destination_child'];s=x['current_confirmed_parent_scope'];si=x['current_confirmed_parent_sense'];le=x['current_confirmed_parent_lexeme'];reading=x['exact_reading'];ord=x['source_ordinal'];source=x['source_exact_role_link']
  rec=x['exact_old_record'];req(x['lane']==lane and rec[0]=='external' and '\t' in rec[1] and x['no_membership_frequency_or_rank_mutation'] and x['candidate_cap_not_transferred'] and not x['certification'],'non-typed or unsafe request')
  req(old_rank['model']==old and old_rank['lane']==lane and old_rank['rank_ordinal']==ord and old_rank['pool_sha256']==x['old_pool_sha256'] and
      rec==[old_rank['kind'],old_rank['ref'],old_rank['old_F_upper'],old_rank['current_F_upper']] and
      source in old_rank['proof_links'] and source['scope_only'] and source['reading_key']==reading,
      'exact prior ordinal/reading proof differs')
  rev=event.get('revision')
  if rev is None:
   cur,=one(c,f'select payload from {V125} where legacy_model=?',(old,))
  else:
   cur,=one(c,f'select payload from {V126} where revision=? and legacy_model=?',(rev,old))
  ev=json.loads(cur)
  pa=ev['original_rank']['stage643_model_rank'][1]; pool=json.loads(pa)
  req(ev['lane']==lane and not ev['legacy_model_survives'] and not ev['comparator_arrays_copied_to_children'] and ev['packet_sha256']==event['proof'] and
   event['legacy_model']==old and ev['exact_scope_routing']==event['exact_scope_lookup'] and ev['exact_scope_routing'][s]==child and
   H(pa)==x['old_pool_sha256'] and pool['recorded_competitors']==event['underlying_provenance'] and pool['recorded_competitors'][ord]==rec,
   'archived owner topology/rank lock differs')
  tab=source['table'];cols=proof['columns']; row=proof['row']
  req(proof['table']==tab and cols[1]=='reference' and row[:3]==[old,rec[1],reading] and H(row[-1])==source['source_proof_sha256'],'source proof extraction differs')
  curproof=one(c,'select * from '+ident(tab)+' where '+ ' and '.join(ident(k)+'=?' for k in cols[:3]),tuple(row[:3]))
  req(list(curproof)==row,'original reviewed same-scope proof bytes changed')
  rog=x['original_parent_lock'];req((rog.get('scope',rog.get('id')),rog['sense'])==(s,si),'prior documented parent ID/sense changed')
  his=ev['original_membership_payloads'][s]
  hh=rog.get('membership_payload_sha256',rog.get('base_hash'))
  if isinstance(hh,dict):hh=hh[lane]
  # Old documentary locks can predate intervening editorial metadata, so the exact
  # prior proof SHA remains authority; the immediate owner preimage must still agree.
  req(hh is None or re.fullmatch('[0-9a-f]{64}',hh),'invalid archived source parent hash')
  stored=ev['original_admitted_binding_locks'][s]
  req((stored['scope'],stored['sense'],stored['lexeme'])==(s,si,le) and
      {'scope':s,'sense':si,'model':child} in parent['live_scopes'] and parent['lexeme']==le,
      'exact archived parent or approved child scope drift')
  mi=one(c,'''select m.sense_id,m.lexeme_id,m.family,m.language,m.payload,b.model_id,d.family,d.language
                 from membership m join binding b on b.membership_id=m.id
                 join model d on d.id=b.model_id where m.id=?''',(s,))
  req(mi[:4]==(si,le,old_rank['family'],old_rank['language']) and mi[5:]==(child,*mi[2:4]) and
      json.loads(mi[4])['documented_model']==child and
      not c.execute('select 1 from suspended_experimental_binding where scope=?',(s,)).fetchone(),
      'live parent membership is unconfirmed or no longer routed into exact child')
  req(not c.execute('select 1 from model where id=?',(old,)).fetchone(),'old model has resurrected')
  key=lane,old,ord,reading
  req(key not in out,'duplicate exact displaced role key')
  out[key]=dict(lane=lane,model=child,exact_reading=reading,reference=rec[1],archived_legacy_model=old,archived_rank_ordinal=ord,
   documentary_child_role='previously_proven_exact_reading_of_this_child_only',source_role_sha256=source['source_proof_sha256'],
   confirmed_parent_scope=s,confirmed_parent_sense=si,confirmed_parent_lexeme=le,
   original_abandoned_bucket_payload_sha256=H(cur),pre_repartition_parent_payload_sha256=H(his),
   packet_sha256=pin,whole_competitor_coverage_still_open=True,whole_comparator_reinserted=False,old_cap_transferred=False,
   frequency_changed=False,rank_changed=False,membership_admitted=False,strict_or_global_certified=False,route_proof=x)
 return out
def dump(c):
 """Cumulative deterministic digest of all non-derived schema and rows (including proofs)."""
 result={}
 for t,s,typ in c.execute("select name,sql,type from sqlite_schema where name not like 'sqlite_%' order by name"):
  h=hashlib.sha256((s or '').encode());rows=0
  if typ=='table':
   cols=c.execute('pragma table_info('+ident(t)+')').fetchall()
   order=','.join(str(i+1)for i in range(len(cols)))
   for row in c.execute('select * from '+ident(t)+' order by '+order):
    h.update((J([{'blob':v.hex()} if isinstance(v,bytes) else v for v in row])+'\n').encode());rows+=1
  result[t]=dict(type=typ,sha256=h.hexdigest(),rows=rows)
 return result
def apply(c,lane,pin,rr):
 req(not c.in_transaction,'active transaction')
 c.execute('begin immediate')
 try:
  before=c.total_changes
  expected=verify(c,lane,pin,rr)
  c.execute(f'''create table if not exists {TABLE}(
    lane text not null, legacy_model text not null, source_ordinal integer not null,
    exact_reading text not null, child_model text not null,payload text not null,
    primary key(lane,legacy_model,source_ordinal,exact_reading)) without rowid''')
  old={tuple(z[:4]):tuple(z[4:]) for z in c.execute(f'select * from {TABLE}')}
  req(set(old)<=set(expected),'existing role from absent packet')
  for key,rec in sorted(expected.items()):
   dest=(rec['model'],J(rec))
   if key in old:req(old[key]==dest,'immutable prior documentary route differs')
   else:c.execute(f'insert into {TABLE} values (?,?,?,?,?,?)',(*key,*dest))
  req(c.total_changes-before==len(expected)-len(old),'unexpected SQLite changes')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
 except BaseException:
  c.rollback();raise
 c.commit()
 return dict(lane=lane,applied=len(expected)-len(old),roles=len(expected),models=len({x['model'] for x in expected.values()}),
   packet_sha256=pin,only_mutated_table=TABLE,whole_comparator_changes=0,rank_changes=0,frequency_changes=0,membership_changes=0)
def audit(c,lane,pin,rr,predecessor=None):
 want=verify(c,lane,pin,rr)
 got={tuple(z[:4]):tuple(z[4:])for z in c.execute(f'select * from {TABLE}')}
 req(got=={k:(v['model'],J(v)) for k,v in want.items()},'sidecar is not the exact proof map')
 diff=None
 if predecessor is not None:
  a=dump(predecessor);b=dump(c);diff={k:{'before':a.get(k),'after':b.get(k)} for k in sorted(a.keys()|b.keys()) if a.get(k)!=b.get(k)}
  req(set(diff)=={TABLE} and diff[TABLE]['before'] is None,'unapproved database diff')
 handoff=[want[k] for k in sorted(want,key=lambda z:(want[z]['model'],z))]
 return dict(lane=lane,packet_sha256=pin,roles=len(handoff),whole_comparator_coverage_still_open=True,changed_tables=diff,
    routes_sha256=H(''.join(J(x)+'\n'for x in handoff))),handoff
def connect(p,mode):return sqlite3.connect(p.resolve().as_uri()+'?mode='+mode,uri=True)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('action',choices=['apply','audit'])
 for k in ('index','packet','root'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=['less','cond'],required=True)
 p.add_argument('--predecessor',type=Path);p.add_argument('--out',type=Path)
 a=p.parse_args();pin,rr=load(a.root,a.packet,a.lane)
 with connect(a.index,'rw' if a.action=='apply' else 'ro')as c:
  if a.action=='apply':
   c.execute('pragma foreign_keys=on');out=apply(c,a.lane,pin,rr)
  else:
   req(a.out is not None,'audit requires output directory');req(a.predecessor is not None,'audit requires unchanged predecessor')
   with connect(a.predecessor,'ro')as pred:out,rows=audit(c,a.lane,pin,rr,pred)
   a.out.mkdir(parents=True,exist_ok=True)
   (a.out/f'{a.lane}-child-exact-displaced-documentary-roles.jsonl').write_text(''.join(J(x)+'\n'for x in rows))
   (a.out/f'{a.lane}-child-exact-displaced-documentary-audit.json').write_text(J(out)+'\n')
 print(J(out))
