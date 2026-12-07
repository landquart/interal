#!/usr/bin/env python3
"""Rejoin exact anonymous origin readings without naming the rank identity.

Cond German uses a previously pinned less proof of the identical physical slot.
No general anonymous comparison is matched by frequency or spelling.
"""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import ARCH,MIRRORS
from reconcile_national_formation import canon,digest,require
from national_model_frequency_handoff import TABLES
T='stage643_v108_documentary_origin_and_crosslane_scope'
BASE={'less':'241663b46420807fe12c02192697c0c45b4685a985bcaa478a292e970b1465a1',
      'cond':'abce3c4b3ceb5deac35c72453f1bfe4119a78e1971e46e67e9ee8d9a135ff6a6'}
FILE={'less':('v108-less-exact-prior-origin-source-roles.jsonl','2c57c68c05b81e22448069564fd8d59b537b79d6061618611fb58e118b8414ac'),
      'cond':('de-v107-fresh-cond-coordinate-only.jsonl','1f089e3f0f47bd5cb56f08c0c42f5f0706610701a71512ec97a1c05aa89ee024')}
sha=lambda b:hashlib.sha256(b).hexdigest()
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
def run(n,proof,archive,frozen,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 name,h=FILE[lane];fp=proof/name;require(digest(fp)==h,'exact review packet changed')
 rows=list(map(json.loads,fp.read_bytes().splitlines())); ans={}
 require(len(rows)=={'less':3,'cond':8}[lane],'packet size drift')
 def dbfile(ln,name):
  return n/f'active-handoff-v107/{ln}/{ln}-{name}.jsonl.gz'
 assets={}
 def read(p,o):
  if p not in assets:assets[p]=(digest(p),gzip.open(p,'rb').readlines())
  hh,lines=assets[p];b=lines[o['line']-1]
  require(o['export_sha256']==hh and o['row_sha256'] in {sha(b),sha(b.rstrip(b'\n'))},'independently pinned source locator moved')
  return json.loads(b)
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db:
  if lane=='less':
   require(digest(frozen)=='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','source frozen reading edition drift')
   idx={x['source_line'] for x in rows}
   with gzip.open(frozen,'rb')as f:
    readings={}
    for i,b in enumerate(f,1):
     if i in idx:readings[i]=b.rstrip(b'\r\n')
     if i==max(idx):break
   ss={x['active_lexical_anchor']['archive_sense_line']for x in rows}
   with zipfile.ZipFile(archive)as ar:known={i:b for i,b in enumerate(ar.open('database/senses.jsonl'),1)if i in ss}
   g=n/'v91-bulk-exact/gcide-0.54.tar.xz';require(digest(g)==GC,'GCIDE approved witness edition')
   with tarfile.open(g,'r:xz')as ar:
    members={z['member']:ar.extractfile(z['member']).read()for z in {q['member']:q for x in rows for q in x['approved_source']}.values()}
   for x in rows:
    require(x['lane']==lane and x['language']=='en' and all(x[t]for t in ('anonymous_ref_remains_null','conservative_origin_scope_only',
           'no_rank_admissibility_frequency_or_membership_change','no_typed_rank_identity_inferred')),'rank origin review broadened')
    m=x['origin_model'];word=x['word'];pos=x['source_pos'];v=x['active_lexical_anchor']
    r=readings[x['source_line']];e=json.loads(r);q=e['senses'][x['slot']]
    require((e['word'],e['pos'],e['etymology_text'],q['id'],q['glosses'],sha(r))==(word,pos,x['source_etymology'],x['source_sense'],x['exact_gloss'],x['source_line_sha256'])
       and not q.get('form_of') and not q.get('alt_of'),'exact physical original sense is not eligible for same narrow documentary consideration')
    ab=known[v['archive_sense_line']]
    bp,=db.execute('select m.payload from membership m join binding t on t.membership_id=m.id where m.id=? and m.sense_id=? and t.model_id=?',(v['live_scope'],v['id'],m)).fetchone()
    require(v['archive_sense_line_sha256'] in {sha(ab),sha(ab.rstrip(b'\n'))} and json.loads(ab)['gloss']==json.loads(bp)['gloss']==v['gloss'],'exact prior active anchor')
    for gg in x['approved_source']:
     b0=members[gg['member']];b=b0[gg['byte_offset']:gg['byte_stop']]
     require(gg['archive_sha256']==GC and sha(b0)==gg['member_sha256'] and sha(b)==gg['block_sha256'],'original documentary block drift')
     for tag,label in ((b'def','definition_sha256_list'),(b'ety','etymology_sha256_list')):
      require([sha(b1)for b1 in re.findall(rb'<'+tag+rb'>(.*?)</'+tag+rb'>',b,re.S)]==gg[label],'original exact documentary locus drift')
    gds=x['exact_origin_mirror_guards'];require(len(gds)==2 and {g['mirror']for g in gds}==MIRRORS,'two exact mirror guards required')
    main=None
    for g0 in gds:
     t=g0['mirror'];locus,=g0['exact_original_prior_locators'];origin,=g0['candidate_origins']
     pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
     rp,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
     op,=db.execute('select payload from stage643_prior_frontier_bound where rank_table=? and model=? and ordinal=?',(t,m,locus['ordinal'])).fetchone()
     pt,rt,ot=map(json.loads,(pp,rp,op));i=g0['pool_ordinal'];z=g0['row']
     require(g0['model']==m and (sha(pp.encode()),sha(rp.encode()),sha(op.encode()),pt['recorded_competitors'][i])==
      (g0['current_pool_sha256'],g0['current_rank_sha256'],locus['payload_sha256'],z) and z[0:2]==['prior:outside_open',None],
      'guard on actual ranked anonymous row failed')
     require(ot['origin_candidates']==[origin] and origin['origin_model']==m and origin['word']==origin['original']['word']==word and
      ot['reconciled']==[z[0][len('prior:'):],None,z[-1]] and rt['open_prior_competitors'].count(ot['reconciled'])==1 and
      pt['recorded_competitors'].count(z)==1 and pt['representative_F_lower']==g0['rank_floor'] and z[-1]>=g0['rank_floor'],'not a unique active origin-proof join')
     require(any(c['lexeme']==v['lexeme_id'] and c['F']==v['confirmed_typed_F'] for c in rt['documented_candidates']),'active exact candidate interval drift')
     if t=='stage643_model_rank':main=[sha(pp.encode()),i,z[0],z[1],z[-1]]
    require(main is not None,'missing primary keyed locator')
    ref='origin-only:'+main[0]+':'+str(main[1]);key=x['source_sense']
    require((m,ref,key) not in ans,'duplicate origin-only row')
    ans[m,ref,key]=dict(lane=lane,language='en',word=word,pos=pos,classification=x['classification'],origin_lock=main,
      rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  else:
   cov=n/'v87-typed-coverage/typed-native-source-reading-coverage.jsonl.gz'
   for x in rows:
    m,r,k=x['model'],x['ref'],x['exact_rank_ordinal'];w,p=r.split('\t');z=x['physical_source_reading'];key=x['direct_reading_key']
    a1=read(dbfile('cond','exact-recorded-competition'),x['exact_recorded_source_locus'])
    a0=read(dbfile('less','exact-recorded-competition'),x['prior_less_projection'])
    for a,l in ((a0,'less'),(a1,'cond')):require((a['lane'],a['model'],a['ref'],a['kind'])==(l,m,r,'external'),'same named comparator absent')
    old=x['prior_less_documentary_preimage'];raw=x['prior_less_payload']
    require(old in a0['proof_links'] and old['scope_only'] and old['reading_key']==key and
      old['source_proof_sha256']==sha(canon(raw).encode()) and old['classification']=='documented_same_first_event_for_exact_dictionary_reading',
      'exact prior same-event scope proof not identical')
    require(x['only_slot_and_gloss_licensed'] and not x['count_as_new_source_or_reading'] and
      a1['rank_ordinal']==k and a1['pool_sha256']==x['exact_recorded_pool_sha256'] and not any(g['reading_key']==key for g in a1['proof_links']),
      'new conditional projection expected')
    for ll in ('less','cond'):
     b=read(cov,x['physical_coverage_loci'][ll])
     require((b['lane'],b['model'],b['reference'])==(ll,m,r),'different frozen proof context')
     q,=[u for u in b['source_readings']if all(u[t]==z[t]for t in ('physical_line','source_edition','raw_sha256','slot','formation_literal'))]
     require(key==f"{q['source_edition']}:{q['physical_line']}:{q['slot']['slot']}" and not q['slot']['alt_of'] and not q['slot']['form_of'],'not same physical head and slot')
     a=read(dbfile(ll,'approved-lexeme-frequency-intervals'),x['active_scope_loci'][ll])
     require(any(t['model']==m and t['scope']==x['matched_active_model_scope']['id'] for t in a['live_scopes']),'cross-lane active identifier not the same')
    bs=x['matched_active_model_scope']
    bp,si,ww=db.execute('select m.payload,m.sense_id,l.word from membership m join binding t on t.membership_id=m.id join lexical_identity l on l.id=m.lexeme_id where m.id=? and t.model_id=?',(bs['id'],m)).fetchone()
    require(bs['membership_payload_sha256']['less']==bs['membership_payload_sha256']['cond']==sha(bp.encode()) and
       (si,ww,json.loads(bp)['gloss'],json.loads(bp)['documented_first_component'])==(bs['sense'],bs['word'],bs['gloss'],bs['first_component']),
       'current active model source differs between lanes')
    pp,=db.execute("select payload from stage643_current_recorded_pool where model=? and rank_table='stage643_model_rank'",(m,)).fetchone()
    rp,=db.execute("select payload from stage643_model_rank where model=?",(m,)).fetchone()
    require(sha(pp.encode())==a1['pool_sha256'] and sha(rp.encode())==x['exact_rank_payload_sha256'] and
       json.loads(pp)['recorded_competitors'][k]==['external',r,a1['old_F_upper'],a1['current_F_upper']],'current cond rank witness differs')
    require((m,r,key) not in ans,'duplicate source crosslink')
    ans[m,r,key]=dict(lane=lane,language='de',word=w,pos=p,classification='reused_exact_prior_documentary_reading_in_conditional_projection',
      rank_changed=False,frequency_changed=False,membership_admitted=False,other_readings_remain_open=True,underlying_source=x)
  for t in set(TABLES)&{t[0]for t in db.execute('select name from sqlite_schema')}:
   cols=[a[1] for a in db.execute('pragma table_info('+t+')')]
   require(len(cols)==4 and all(s.isidentifier()for s in cols),'unknown prior proof schema')
   for k in ans:require(not db.execute('select 1 from '+t+' where '+' and '.join(a+'=?'for a in cols[:3]),k).fetchone(),'scope typed more than once')
 require(len(ans)==len(rows),'exact scope count')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(model text,reference text,reading text,payload text not null,primary key (model,reference,reading)) without rowid')
   db.executemany('insert into '+T+' values (?,?,?,?)',[(*k,canon(x))for k,x in sorted(ans.items())])
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),roles=len(ans),rank_or_membership_changed=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','frozen','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.frozen,a.prev,a.out,a.lane)))
