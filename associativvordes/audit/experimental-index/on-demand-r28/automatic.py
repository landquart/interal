"""Exact candidate orchestration. Signatures select shards only, never validate a reading."""
from engine import *
import bz2,zipfile,zlib,xml.etree.ElementTree as ET
from probe import source_version,LANG3
def stamp(e,path):
 s=(e.root/path).stat();return [path,s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def bit(w):return zlib.crc32(w.encode())&262143
def sig(e,path):
 b=bytearray(32768)
 for rows in e.readshard(path).values():
  for r in rows:
   i=bit(r['word']);b[i>>3]|=1<<(i&7)
 return zlib.compress(b).hex()
def word_rows(e,l,w):
 from prepared import pdb
 db=pdb(e,'v5',l)
 if db is not None:
  import struct
  r=db.execute('select coords from loc where h=?',(zlib.crc32(w.encode()),)).fetchone();out=[]
  for sh,j in struct.iter_unpack('>BI',r[0] if r else b''):
   a=address('members/'+l+'/%02x.json.gz'%sh,j);f,item=e.at(a,l)
   if item['word']==w:out.append(dict(word=w,v5_family=f,lemma_id=item['lemma_id'],address=a,status='search_candidate'))
  return out
 paths=[r[0] for r in e.q.execute('select path from v5_evidence_shard where path like ? order by path',('members/'+l+'/%',))]
 stats=[stamp(e,p) for p in paths]
 def collect():
  i=bit(w);out=[]
  for p,s in zip(paths,stats):
   if e.cache:
    v,_=e.cached('shard_word_signature',s,lambda:sig(e,p))
    if not zlib.decompress(bytes.fromhex(v))[i>>3]&(1<<(i&7)):continue
   for j,(f,r) in enumerate(e.flat(p)):
    if r['word']==w:out.append(dict(word=w,v5_family=f,lemma_id=r['lemma_id'],address=address(p,j),status='search_candidate'))
  return out
 return e.cached('exact_word_addresses',[l,w,stats],collect)[0]
def native_page(e,l,words,token):
 from prepared import pdb,rurows
 out={w:[] for w in words}
 for k in ('glemm','ruwordnet'):
  if k not in token or (k=='ruwordnet' and l!='ru'):continue
  db=pdb(e,k,l)
  if db is None:
   fallback=_native_stream(e,l,words,{k:token[k]})
   for w in words:out[w].extend(fallback[w])
  elif k=='glemm':
   for w in words:out[w].extend([p,pp,cp,'GLeMM2:'+l+':'+str(n),None] for p,pp,cp,n in db.execute('select p,pp,cp,n from g where w=? order by n',(w,)))
  else:
   for w in words:
    for s,rels in rurows(db,w):
     out[w].extend([p,a.split('-')[1],s.split('-')[1],'RuWordNet:'+s,a] for a,p in rels)
 return out
def _native_stream(e,l,words,token):
 # Batch every not-yet-indexed spelling on this page in one sequential pass per provider.
 memo=getattr(e,'_auto_native',{});e._auto_native=memo
 def key(w):return sha(data(['possible_native_readings',e.rule,[l,w,token]]).encode())
 out={}
 for w in words:
  k=key(w)
  if k in memo:out[w]=memo[k];continue
  row=e.cache.execute('select payload from local_candidate_cache where k=?',(k,)).fetchone() if e.cache else None
  if row:out[w]=json.loads(row[0])
 missing={w:[] for w in words if w not in out}
 if missing and 'glemm' in token:
  with zipfile.ZipFile(e.resources['glemm']) as z,z.open('GLeMM/'+LANG3[l]+'/defs.tsv.bz2') as h,bz2.BZ2File(h) as f:
   for n,b in enumerate(f,1):
    v=b.decode().rstrip('\r\n').split('\t')
    if len(v)==9 and v[2] in missing:missing[v[2]].append([v[0],v[1],v[3],'GLeMM2:'+l+':'+str(n),None])
 if missing and l=='ru' and 'ruwordnet' in token:
  for _,v in ET.iterparse(e.resources['ruwordnet'],events=('end',)):
   if v.tag!='sense' or v.find('derived_from') is None:continue
   w=v.get('name','').lower()
   if w in missing:
    s=v.get('id')
    for p in v.findall('derived_from/sense'):
     a=p.get('id');missing[w].append([p.get('name','').lower(),a.split('-')[1],s.split('-')[1],'RuWordNet:'+s,a])
   v.clear()
 for w,a in missing.items():
  out[w]=a;memo[key(w)]=a
  if e.cache:e.cache.execute('insert or replace into local_candidate_cache values(?,?,?)',(key(w),'possible_native_readings',data(a)))
 if e.cache and missing:e.cache.commit()
 return out
def guards(e,row,l):
 a=row['address'];sh,j=a['shard'],a['ordinal'];w=row['word'];f=row['v5_family'];out=[]
 for t,col in [('r27','independent_reference_sense'),('r28','reference_source')]:
  for ci,ei,s in e.q.execute('select component_ordinal,evidence_ordinal,'+col+' from scoped_false_friend_'+t+' where shard=? and ordinal=?',(sh,j)):
   out.append(e.run(dict(kind='component',lang=l,word=w,family=f,target=s,address=a,component=ci,evidence=ei)))
 for rec,scope in e.q.execute('select source_record,scope from sense_guard_r20 where shard=? and ordinal=?',(sh,j)):
  out.append(e.run(dict(kind='source_witness',lang=l,word=w,family=f,target=scope,address=a,source_record=rec.split(';')[0])))
 for x,y,path in e.q.execute('select first_source_ordinal,second_source_ordinal,source_relpath from donor_witness_guard where family=?',(f,)):
  ev=e.readshard(path)[f]['relation_evidence']
  if w in (ev[x]['word'],ev[y]['word']) and l==ev[x]['language']:
   out.append(e.run(dict(kind='donor',lang=l,word=ev[x]['word'],other_word=ev[y]['word'],family=f,target='same_immediate_donor',donor_ordinals=[x,y])))
 return out
def auto(e,z,freq):
 l=z['lang'];w=z.get('word');group=z.get('v5_family');off=z.get('offset',0);n=z.get('limit',10)
 if not isinstance(z.get('target'),str) or not z['target'] or not isinstance(z.get('family'),str) or not (w or group):raise ValueError('family, target, lang and word or v5_family required')
 if type(off)!=int or off<0 or type(n)!=int or not 1<=n<=50:raise ValueError('offset>=0; limit 1..50')
 f=e.family(z['family']);valid=f and f['target']==z['target']
 if group:
  pg=e.search(dict(z,limit=n));rows=pg['rows'];total=pg['total']
 else:
  allrows=word_rows(e,l,w);total=len(allrows);rows=allrows[off:off+n]
 words=distinct(([w] if w else [])+[r['word'] for r in rows]);registry={};tok=None
 for word in words:
  refs=e.discover(dict(lang=l,word=word),f['id']) if valid else []
  vals=[]
  for r in refs:
   args=dict(family=f['id'],target=f['target'],lang=l,word=word,kind=r['kind'],pos=r['pos'],sense=r['sense'])
   if r.get('source')=='D423':args.update(kind='protected',membership_id=r['evidence_ref'])
   vals.append(e.run(args,freq))
  registry[word]=vals
 native={}
 if valid and e.resources.get('kaikki') and (e.resources.get('glemm') or (l=='ru' and e.resources.get('ruwordnet'))):
  tok=source_version(e,z);native=native_page(e,l,words,tok)
 donor=[];forms=[group] if group else e.readshard('aliases/'+bucket(alias(z['family']))+'.json.gz').get(alias(z['family']),[])
 for ff in distinct(forms):
  for x,y,path in e.q.execute('select first_source_ordinal,second_source_ordinal,source_relpath from donor_witness_guard where family=?',(ff,)):
   ev=e.readshard(path)[ff]['relation_evidence']
   if ev[x]['language']==l and any(ww in (ev[x]['word'],ev[y]['word']) for ww in words):
    donor.append(e.run(dict(kind='donor',lang=l,word=ev[x]['word'],other_word=ev[y]['word'],family=ff,target='same_immediate_donor',donor_ordinals=[x,y])))
 for row in rows:
  a=row['address'];w0=row['word'];row['witness_guards']=guards(e,row,l);found=[]
  if valid:
   for r in e.discover(dict(word=w0,lang=l),f['id']):
    if r['kind']=='derivative' and r.get('source')!='D423':
     val=e.run(dict(kind='derivative',family=f['id'],target=f['target'],word=w0,lang=l,sense=r['sense'],pos=r['pos'],address=a),freq)
     if val['status']=='confirmed':found.append(val)
   if 'kaikki' in e.resources and ('glemm' in e.resources or (l=='ru' and 'ruwordnet' in e.resources)):
    if tok is None:tok=source_version(e,z)
    for p,pp,cp,s,prs in native.get(w0,[]):
     anchors=records(e.d,"select id,sense,original_pos from record_path where language=? and word=? and family=? and active=1 and disposition='catalogue'",l,p,f['id'])
     anchors=[x for x in anchors if canonical_pos(x['original_pos'])==pp]
     if not anchors:continue
     for j,(ff,m) in enumerate(e.flat(a['shard'])):
      if ff!=row['v5_family'] or m['word']!=p:continue
      for x in anchors:
       args=dict(kind='probe',lang=l,word=w0,family=f['id'],target=f['target'],address=a,sense=s,pos=cp,parent_id=x['id'],parent_sense=x['sense'],parent_ordinal=j)
       if prs:args['parent_source_reading']=prs
       if s.startswith('GLeMM2:') and e.q.execute("select 1 from derivative_scope_ledger_r24 where source_row_id=? and parent_d423=? and status='incompatible_for_this_parent_reading'",(s,x['id'])).fetchone():args['kind']='definition_witness'
       found.append(e.run(args,freq))
  row['readings']=found
  row['status']='has_confirmed_scoped_reading' if any(v['status']=='confirmed' for v in found) else 'insufficient_evidence'
 return dict(rows=rows,total=total,native_reading_candidates=native,donor_witnesses=donor,searchable=True,next_offset=off+n if off+n<total else None,registry_readings=registry,target_matched=bool(valid),scope='each result is limited to its own sense and address; a witness exclusion is never word-wide',distinct_confirmed_on_page={word:sorted(set(str(x.get('claim',{}).get('sense')) for row in rows if row['word']==word for x in row['readings'] if x['status']=='confirmed')) for word in words})
