from pathlib import Path
import os
version=os.environ.get("CHECKPOINT","92")
import gzip,json,hashlib,sqlite3
P=Path(__file__).parent
h=lambda b:hashlib.sha256(b).hexdigest()
M='stage643:model:fund:ru:latin-pivot:fundo'
W=('конфуз','фондю');REF=[w+'\tnoun' for w in W]; A='s642:lexeme:cd5f9e43eb257650707660171828fcaa6345a9e2da0e0c0f60ec776d0135800b'
out={}
for lane in ('less','cond'):
 out[lane]={}
 z=P.parent/f'live-v{version}'/f'{lane}.sqlite.gz'
 d=sqlite3.connect(':memory:'); d.deserialize(gzip.open(z,'rb').read()); d.execute('pragma query_only=ON')
 tables={t[0] for t in d.execute("select name from sqlite_master where type='table'")}
 out[lane]['archive_and_owner']={}
 for t in sorted(tables):
  if not any(w in t for w in ('owner','protect','exclus','admission')) and t not in ('membership','intake_identity','residual','archive_group','lexical_identity'):continue
  if t in ('lexical_identity','membership','intake_identity','residual','archive_group') and not t=='lexical_identity':
   if not any('payload'==r[1] for r in d.execute('pragma table_info('+t+')')):continue
   cols=['payload']
  else:
   cols=[x[1] for x in d.execute('pragma table_info('+t+')')]
  term=' OR '.join(f'instr(CAST("{c}" AS TEXT),?) > 0' for c in cols for _ in W)
  rows=d.execute(f'SELECT * FROM "{t}" WHERE '+term,list(W)*len(cols)).fetchall()
  out[lane]['archive_and_owner'][t]=[{'row_key':r[0],'data_sha256':h(str(r).encode()),'same_term_snippets':[[w,str(v)[max(0,str(v).find(w)-65):str(v).find(w)+len(w)+100]] for v in r for w in W if w in str(v)]} for r in rows]
 out[lane]['anchors']=[]
 for i,s,p,bp in d.execute('select m.id,m.sense_id,m.payload,b.model_id FROM membership m JOIN binding b ON b.membership_id=m.id WHERE m.lexeme_id=? AND b.model_id=?',(A,M)):
  out[lane]['anchors'].append({'scope':i,'sense':s,'payload_sha256':h(p.encode()),'payload':json.loads(p),'binding_payload_sha256':h(bp.encode()),'binding_model':bp})
 out[lane]['model']=dict(d.execute('select id,payload from model where id=?',(M,)).fetchall())
 out[lane]['rank']={}
 for t in ('stage643_model_rank','stage643_working_rank'):
  pp,=d.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(M,t)).fetchone()
  rp,=d.execute('select payload from '+t+' where model=?',(M,)).fetchone()
  p,q=json.loads(pp),json.loads(rp)
  pool=p['recorded_competitors']; ours=[(i,x) for i,x in enumerate(pool) if x[:2] in [['external',r] for r in REF]]
  assert len(ours)==2
  out[lane]['rank'][t]=dict(pool_sha256=h(pp.encode()),rank_sha256=h(rp.encode()),source_records=ours,pool=p,rank=q,retained=[x for x in pool if x[:2] not in [['external',r] for r in REF]])
 out[lane]['historical_ledgers']={}
 for t in sorted(tables):
  if t not in ('stage643_national_competitor_evidence','stage643_v68_russian_source_handoff','stage643_v29_russian_scoped_literal_evidence','stage643_v29_documented_exact_archived_comparison_reassignment'):continue
  cs=[r[1] for r in d.execute('pragma table_info('+t+')')]; col=cs[0]
  rows=d.execute(f'SELECT * FROM "{t}" WHERE "{col}"=?',(M,)).fetchall()
  out[lane]['historical_ledgers'][t]=[dict(key=list(c[:-1]),payload=json.loads(c[-1]),payload_sha256=h(c[-1].encode())) for c in rows if any(w in str(c) for w in W)]
 d.close()
(P/f'rank-audit-v{version}.json').write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
