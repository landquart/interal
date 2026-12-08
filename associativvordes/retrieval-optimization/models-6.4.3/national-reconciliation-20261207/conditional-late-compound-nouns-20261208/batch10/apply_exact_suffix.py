"""Small reversible evidence overlay; no base-table or rank changes."""
import argparse, collections, gzip, hashlib, itertools, json, pathlib, shutil, sqlite3
P=pathlib.Path(__file__).resolve().parent
BASE='0dca49f72a51f79e283844273924dffd06422eccc27f0fb1505f6adda2fe20fb'
METHODOLOGY='2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'
T='stage643_conditional_exact_later_suffix_fifth_batch_20261208'
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def H(x):return hashlib.sha256(J(x).encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def data(p):
 with gzip.open(P/p,'rt')as f:return list(map(json.loads,f))
def req(ok,err):
 if not ok:raise ValueError(err)
def ro(p):return p.resolve().as_uri()+'?mode=ro&immutable=1'
def derived(first, model):
 return bool(first and first not in ('root','direct','base','zero') and 'direct' not in model.split(':'))
def plan(p):
 req(sha(p)==BASE,'not exact conditional V163')
 c=sqlite3.connect(ro(p),uri=True)
 D=json.loads((P/'decisions5.json').read_text())
 prior=set()
 for t in ('stage643_conditional_exact_later_suffix_proof_20261208','stage643_conditional_exact_later_suffix_rank_transfer_20261208','stage643_conditional_exact_later_suffix_second_batch_20261208','stage643_conditional_exact_later_suffix_third_batch_20261208','stage643_conditional_exact_later_suffix_archived_comparison_20261208','stage643_conditional_exact_later_suffix_fourth_batch_20261208','stage643_conditional_exact_later_suffix_companywide_archive_20261208'):
  prior.update(x[0] for x in c.execute('select id from '+t))
 S={z['row']['reference']:[] for z in data('direct-suffix-leads.jsonl.gz') if z['row']['reference'] in D}
 for z in data('direct-suffix-leads.jsonl.gz'):
  if z['row']['reference'] in S:S[z['row']['reference']].append(z)
 req(set(S)==set(D) and all(len(v)==1 for v in S.values()),'no uniquely attested exact candidate reference')
 qs={r:v[0] for r,v in S.items()}
 A={(a['source_sha256'],a['line']):a for a in data('exact-parent-articles.jsonl.gz')}
 am={a['membership']:a for a in data('conditional-base-anchors-v151.jsonl.gz')}
 live=collections.defaultdict(list); arc=collections.defaultdict(list)
 for model,raw in c.execute("select model,payload from stage643_current_recorded_pool where rank_table='stage643_model_rank'"):
  q=json.loads(raw)
  for rec in q['recorded_competitors']:
   if rec[0]=='external':live[q['language'],q['family'],rec[1]].append((model,rec))
 for t in ('stage643_owner_postroot_batch_model_split','stage643_owner_postroot_batch_model_split_history'):
  for old,raw in c.execute('select legacy_model,payload from '+t):
   x=json.loads(raw)
   if x.get('lane')!='cond' or x['legacy_model_survives']:continue
   q=json.loads(x['original_rank']['stage643_model_rank'][1])
   for rec in q['recorded_competitors']:
    if rec[0]=='external':arc[q['language'],q['family'],rec[1]].append((old,rec))
 supp=collections.defaultdict(list)
 for raw, in c.execute('select payload from stage643_v163_supplementary_review'):
  a=json.loads(raw);supp[a['census_key']].append(a['slot'])
 out={}; held={}
 for w,(mid,line,reason) in D.items():
  z=qs[w];x=z['row'];ck=x['census_key'];src=x['source'];mid=mid if ':' in mid else 'et11:membership:'+mid
  anc=c.execute('select m.lexeme_id,m.sense_id,m.family,m.language,m.payload,b.model_id from membership m join binding b on m.id=b.membership_id where m.id=?',(mid,)).fetchone()
  req(anc is not None, w+' no parent bound')
  lx,sid,fam,lg,raw,model=anc;pv=json.loads(raw)
  prev=am[mid]
  if (lx,sid,fam,lg,model,pv)!=(prev['lexeme'],prev['sense'],prev['family'],prev['language'],prev['model'],prev['payload']):
   held[w]={'reason':'exact parent changed since snapshot','old_model':prev['model'],'live_model':model};continue
  req((fam,lg,pv['word'])==(x['family'],x['language'],z['base']),w+' parent identity')
  first=pv.get('documented_first_component')
  if not derived(first,model):
   held[w]='no documented earlier formative';continue
  a=A[src[0],line]
  req(a['word']==z['base'] and a['source_sha256']==src[0],w+' wrong exact source parent')
  req(z['quoted_formation'].startswith('From '+z['base']+' + '+z['suffix']),w+' no explicit attachment')
  cs=json.loads(c.execute('select payload from stage643_v163_reconciled_census where id=?',(ck,)).fetchone()[0])
  req((cs['language'],cs['family'],cs['reference'])==(lg,fam,x['reference']),w+' census identity')
  matches=[s for s in cs['slots'] if s['source']==src]
  req(matches==[x['slot']] and x['slot']['status']=='undecided',w+' reading changed')
  if len(cs['slots'])!=1 or cs['supplementary_slots'] or supp[ck]:
   held[w]='multiple source slots; not a whole-scope decision';continue
  all_slots=cs['slots']+cs['supplementary_slots']+supp[ck]
  if any(s['status'] in {'prior_exact_scope_hold','conflicting_documented_routes'} or (s.get('model') and s.get('model')!=model) for s in all_slots):
   held[w]='protected, conflicting or alternatively bound source slot';continue
  if any(s.get('v156_structural_model') not in (None, model) or (s.get('conditional_formation') or {}).get('model') not in (None,model) for s in all_slots):
   held[w]='earlier structural suggestion conflicts with the exact anchor';continue
  if cs['all_prior_source_roles']:
   held[w]='prior scope roles require per-entry attestation';continue
  key=lg,fam,x['reference']; l=live[key];r=arc[key]
  if any(m!=model for m,_ in l) or any((model,v) not in l for _,v in r):
   held[w]={'reason':'recorded competitor requires exact scope transfer','live_model_ids':[m for m,_ in l],'retired_model_ids':[m for m,_ in r],'approved_anchor_model':model};continue
  ev=dict(census_key=ck,source=src,source_kind=x['source_kind'],family=fam,language=lg,reference=x['reference'],
          original_slot_sha256=H(matches[0]),model=model,first_component=first,status='documented_formation_admission_separate',
          parent=dict(membership=mid,sense=sid,lexeme=lx,word=z['base'],article=[a['source_sha256'],a['line'],a['raw_sha256']],pos=a['pos'],binding_payload_sha256=H(pv)),
          formation_type='later_suffix',attaching_element=z['suffix'],formation=z['quoted_formation'],interpretation=reason,
          methodology_sha256=METHODOLOGY,live_pool_occurrences=len(l),archived_pool_occurrences=len(r),
          membership_admitted=False,frequency_changed=False,rank_changed=False)
  k=H([lg,fam,x['reference'],src])
  req(k not in prior,w+' already documented')
  out[k]=ev
 c.close();return out,held
def audit(base,out,expected):
 with sqlite3.connect(ro(out),uri=True)as c:
  c.execute('attach ? as anchor',(ro(base),))
  def schema(db):return dict(c.execute(f"select name,sql from {db}.sqlite_schema where name not like 'sqlite_%'"))
  old,new=schema('anchor'),schema('main')
  req(set(new)-set(old)=={T} and all(new[k]==v for k,v in old.items()),'unexpected schema drift')
  n=0
  for t, in c.execute("select name from anchor.sqlite_schema where type='table' and name not like 'sqlite_%'"):
   order=','.join(str(i+1) for i in range(len(c.execute(f'pragma anchor.table_info("{t}")').fetchall())))
   query='select * from {}."'+t+'" order by '+order
   req(all(x==y for x,y in itertools.zip_longest(c.execute(query.format('anchor')),c.execute(query.format('main')))),('changed original table',t));n+=1
  req(dict(c.execute('select * from '+T))=={k:J(v)for k,v in expected.items()},'plan mismatch')
  req(c.execute('pragma quick_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  return n
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--base',required=True,type=pathlib.Path);p.add_argument('--output',type=pathlib.Path);p.add_argument('--audit',type=pathlib.Path);a=p.parse_args()
 ev,hold=plan(a.base); n=None
 if a.output:
  req(ev and not a.output.exists(),'no accepted evidence or output exists');tmp=a.output.with_suffix('.tmp');req(not tmp.exists(),'stale temp')
  shutil.copyfile(a.base,tmp)
  try:
   with sqlite3.connect(tmp) as c:
    c.execute('create table '+T+'(id text primary key,payload text not null) without rowid')
    c.executemany('insert into '+T+' values(?,?)',[(k,J(v)) for k,v in sorted(ev.items())])
   tmp.replace(a.output)
  finally:tmp.unlink(missing_ok=True)
 if a.audit:n=audit(a.base,a.audit,ev)
 print(J(dict(baseline_sha256=BASE,scope='V163_conditional_only',proofs=ev,held=hold,immutable_tables_checked=n,
              output_sha256=sha(a.output or a.audit) if a.output or a.audit else None)))
