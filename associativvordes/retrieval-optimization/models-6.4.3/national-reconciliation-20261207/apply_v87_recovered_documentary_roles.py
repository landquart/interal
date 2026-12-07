#!/usr/bin/env python3
"""Replay new source-scoped records against the exact recovered V85 pair."""
import argparse,base64,gzip,hashlib,json,math,os,re,shutil,sqlite3,subprocess,tempfile,zipfile
from pathlib import Path
from html import unescape
from reconcile_national_formation import canon,digest,require
T='stage643_v87_exact_recovered_en_de_documentary_roles'
BASE={'less':'ec7166c8dd6254c9d5ad54ffbc9f8dbf6b46ad0216b4a9bb118cc9078ce5d27e',
      'cond':'974a0bc68a3270b17a30535bd37ae8227fce613b090e08b71a75fc3d4a2a873c'}
ARCH='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
PACK={
'gcide-base-records.jsonl':'c89836b1e60ce0d2f74c6ca68bf014f06399aa9c00922ca12d99c3cc12d2933d',
'head-inventory.jsonl':'3c659e17d786d713b0f2743318e6d7873abc1c73ce570b8cd9e14264968c59b5',
'recovered-exact-source-proofs.jsonl':'e9241bdc07c83767a5afadc2d5f009af4f4a5e59c195894376be736f45306a55',
'recovered-german-original-loci.jsonl':'8062189213edff40a581a3c152cab063d502c9fc8b940858a2bca77e66be3ce3',
'recovered-v85-exact-rank-anchors.jsonl':'7f608fec0b10ba21b85353ec431ff365b94c6fae60162707844359053eb1b8cb',
'v86-de-sixb-normalized-v85-roles.jsonl':'87a6122ff51e02b0f8861a485bca541cf4be917d5cf1b54057e13b9d30b4b17b',
'v86-de-two-reconstructed-holds.jsonl':'c43f62bdd9a5271638a173110d6109b0fd69dd179959b28ded0de6bb994d625a'}
sha=lambda b:hashlib.sha256(b).hexdigest()
MIRRORS={'stage643_model_rank','stage643_working_rank'}
def text(p):return ' '.join(unescape(re.sub(r'<[^>]+>',' ',p.read_text(errors='replace'))).split())
def run(n,proof,archive,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'immutable release source drift')
 G={}
 for k,s in PACK.items():
  p=proof/k;require(digest(p)==s,'reviewed source packet bytes differ: '+k)
  G[k]=list(map(json.loads,p.read_bytes().splitlines()))
 rank=n/'active-handoff-v85'/lane/f'{lane}-exact-recorded-competition.jsonl.gz'
 rank_bytes=gzip.open(rank,'rb').readlines();rh=digest(rank)
 now={(x['model'],x['ref'],x['rank_ordinal']):x for x in map(json.loads,rank_bytes)}
 E=G['recovered-exact-source-proofs.jsonl']; V=[x for x in G['recovered-v85-exact-rank-anchors.jsonl'] if x['lane']==lane]
 D=[x for x in G['v86-de-sixb-normalized-v85-roles.jsonl'] if x['lane']==lane]
 H=[x for x in G['v86-de-two-reconstructed-holds.jsonl'] if x['lane']==lane]
 require(len(E)==5 and len(V)==10 and len(D)==8 and len(H)==2,'complete reviewed lane scope changed')
 P1={x['line']:x for x in G['head-inventory.jsonl']};P2={(x['head'],x['pos'],x['line']):x for x in G['recovered-german-original-loci.jsonl']}
 gc={x['record_sha256']:x for x in G['gcide-base-records.jsonl']}
 az={x['base_scope']['line'] for x in D}
 with zipfile.ZipFile(archive) as ar:
  L={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1) if i in az}
 output={}
 def put(x,lang,k,c,governance):
  m=x['model'];ref=x.get('reference',x.get('ref'));w,pos=ref.split('\t',1); i=m,ref,k
  require(w==x['word'] and i not in output and w and pos,'exact source boundary or duplicate role')
  output[i]=dict(lane=lane,language=lang,word=w,pos=pos,classification=c,
    frequency_changed=False,rank_changed=False,membership_admitted=False,other_readings_remain_open=True,
    underlying_source=x,verified_exact_governance=governance)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True) as db:
  def pool(t,m):
   q,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
   return q,json.loads(q)['recorded_competitors']
  def ranked(m,ref,j,pp,rec):
   q,L0=pool('stage643_model_rank',m)
   v=now[m,ref,j]; require(sha(q.encode())==v['pool_sha256']==pp and L0[j]==rec and v['lane']==lane,'actual recorded comparator differs')
   return v
  def active(id0,m):
   q,=db.execute('select m.payload from membership m join binding t on m.id=t.membership_id where m.sense_id=? and t.model_id=?',(id0,m)).fetchone()
   return json.loads(q)
  for x in E:
   w=x['word'];m=x['model'];ref=x['reference'];k=x['reading_key'];a=P1[x['physical_line']];b=base64.b64decode(a['raw_base64'],validate=True);j=json.loads(b);s=j['senses'][x['slot']]
   require(x['no_rank_frequency_membership_or_whole_head_change'] and x['recovery_not_old_packet_bytes'] and
      (a['edition'],a['raw_sha256'],sha(b),j['word'],j['lang_code'],j['pos'],s['id'],s['glosses'],j['etymology_text'])==
      (x['source_edition'],x['raw_sha256'],x['raw_sha256'],w,'en',ref.split('\t')[1],k,x['glosses'],x['literal_formation']),
      'exact frozen English scope drift')
   guard=[z for z in V if (z['model'],z['reference'],z['reading_key'])==(m,ref,k)]
   require({z['rank_table'] for z in guard}==MIRRORS and len(guard)==2,'mirrored guard missing')
   for g in guard:
    t=g['rank_table'];pv,ps=pool(t,m);rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    require(g['database_sha256']==BASE[lane] and (sha(pv.encode()),sha(rp.encode()),ps[g['rank_ordinal']])==
       (g['pool_sha256'],g['rank_sha256'],g['record']) and g['record'][:2]==['external',ref],'exact mirrored compare or base drift')
    for pr in g['unchanged_other_reading_links']:
     require(re.fullmatch('stage643_[a-z0-9_]+',pr['table']) is not None,'old ledger identifier not allowed')
     cols=[x[1] for x in db.execute('pragma table_info('+pr['table']+')')]
     require(len(cols)==4 and all(k0.isidentifier() for k0 in cols),'old ledger shape changed')
     old,=db.execute('select '+cols[-1]+' from '+pr['table']+' where '+' and '.join(a+'=?'for a in cols[:3]),(m,ref,pr['reading_key'])).fetchone()
     require(sha(old.encode())==pr['payload_sha256'] and pr['reading_key']!=k,'earlier meaningful hold not preserved')
   if h:=x.get('historical_base'):
    gg=gc[h['record_sha256']]
    require(sha(base64.b64decode(gg['record_base64'],validate=True))==h['record_sha256'] and
       all(gg[z]==v for z,v in h.items() if z in gg),'exact printed lexical place drift')
   for q in x['sources']:
    p=proof/'en-source'/q['local_extract']; require(p.name==q['local_extract'] and digest(p)==q['preserved_extract_sha256'],'original exact excerpt unavailable')
    compact=text(p);compact=re.sub('([a-z]) ([āūīēō]) ([a-z])',r'\1\2\3',compact,flags=re.I)
    require(q['locator'] in compact,'original English evidence marker drift')
   put(x,'en',k,'documented_exact_second_original_usage',guard)
  for x in D:
   a=x['base_scope'];m=x['model'];ref=x['ref'];j=x['rank_ordinal'];z=x['exact_recorded_source_locus'];t=x['current_exact_comparison']
   b=rank_bytes[z['line']-1];rr=json.loads(b)
   require(z['file_sha256']==rh and z['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))} and
      rr==ranked(m,ref,j,x['exact_recorded_pool_sha256'],[t['kind'],ref,t['old_F_upper'],t['current_F_upper']]) and
      rr['proof_links']==x['prior_proof_links'] and x['no_rank_admission_or_frequency_changes'],'exact prior German candidate guard differs')
   raw=L[a['line']];k=json.loads(raw);v=active(a['id'],m)
   require(sha(raw)==a['raw_line_sha256'] and (k['id'],k['gloss'],v['gloss'],v['scope'],v['lexeme'])==
      (a['id'],a['gloss'],a['gloss'],a['live_scope'],a['lexeme']),'exact current and archived base changed')
   if p0:=x.get('native_locus'):
    o=P2[x['word'],x['pos'],p0['line']]
    require(o['line']==p0['line'] and o['canonical_physical_sha256']==p0['physical_sha256'] and
        o['source_name']==p0['source_name'] and o['source_sha256']==p0['source_sha256'] and p0['slot']==0,
        'recovered older exact-named edition scope changed')
    if x['word']=='Vakuumbombe':
     require(o['lexical_scope_only'] and o['component_parts']==['Vakuum','Bombe'] and x['classification']=='hold_exact_original_source_limit',
        'lexical-only scope would widen')
   for p in x['sources']:
    q=proof/'sixb'/p['path'];require(q.name==p['path'],'nonportable primary locator')
    if p.get('mode')=='original_pdf_pinned_compact_page_fixture':
     l=proof/'sixb'/p['layout_path']
     require(digest(l)==p['layout_sha256'],'compact original page changed')
     if q.exists():
      page=str(p['page']);raw=subprocess.check_output(['pdftotext','-layout','-f',page,'-l',page,str(q),'-'])
      require(digest(q)==p['sha256'] and raw==l.read_bytes(),'full original source/page recomputation drift')
     tx=l.read_text().splitlines(); require(p['excerpt'] in ' '.join(' '.join(tx[i-1] for i in p['lines']).split()),'exact source syntax not present')
    else:require(digest(q)==p['sha256'],'German original authorities changed')
   put(x,'de',x['reading_key'],x['classification'],dict(input=BASE[lane],exact_rank_stream_sha256=rh,ordinal=j,scope_preserved=True))
  for x in H:
   a=x['base_scope'];m=x['model'];j=x['rank_ordinal'];ref=x['ref'];v=now[m,ref,j]
   q=ranked(m,ref,j,x['pool_sha256'],['external',ref,v['old_F_upper'],x['current_F_upper']])
   require(q['confirmed_F_floor']==x['incumbent_F_lower'] and q['comparator_can_affect_representative']==x['can_affect_representative'] and
      x['no_rank_admission_or_frequency_changes'] and x['no_byte_identical_reconstruction_claim'] and active(a['id'],m)['gloss']==a['previously_observed_gloss'],
      'current archive/representative guard differs for German hold')
   for z in x['sources']:
    if z.get('no_original_bytes_claim'):continue
    q=proof/'de-source'/Path(z['path']).name
    require(digest(q)==z['sha256'] and all(s in text(q) for s in z['markers']),'original German context differs')
   k='historical-external-hold:'+sha(canon([x['word'],a['id'],[z.get('sha256') for z in x['sources']]]).encode())
   put(x,'de',k,'hold_exact_recovered_de_source_context_differs',dict(input=BASE[lane],exact_rank_stream_sha256=rh,ordinal=j,scope_preserved=True))
  from national_model_frequency_handoff import TABLES
  ledgers=set(TABLES)&{t[0] for t in db.execute('select name from sqlite_schema')}
  for t in ledgers:
   q0=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(q0)==4 and all(s.isidentifier() for s in q0),'unknown old documentary ledger')
   for k in output:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in q0[:3]),k).fetchone(),'scope typed more than once')
 require(len(output)==15,'restored cohort contains duplicate or missing exact scopes')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  v=Path(tmp)/'index.sqlite'; shutil.copyfile(prev,v)
  with sqlite3.connect(v) as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(output.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(output),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.prev,a.out,a.lane)))
