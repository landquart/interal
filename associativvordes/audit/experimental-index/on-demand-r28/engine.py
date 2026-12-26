"""Offline, scope-exact research verifier. Only the caller's sidecar is writable."""
from pathlib import Path
from functools import lru_cache
import hashlib,json,gzip,re,sqlite3,unicodedata,os,stat
R28='89b3ed1bbab9de14bf9e4dd0a36e76ead7322553e70f528e4a921052eb67d389'
D423='1df6d03c782303455a531fc36cc3baf27cb9a743efb2301fe78a51e832501925'
LOCK='0dcbf6d84d66d038bf76b452267b06021336d86ddb2bc920932baf43a0a1a1e2'
METHOD='Interal-PDF-libfile_7cf59cd316b481919a9d056a6c68f8a5-pp25-30'
LANG={'en','de','fr','es','it','ru'}
POS={'noun':'N','verb':'V','adj':'A','adjective':'A','adv':'R','adverb':'R','n':'N','v':'V','a':'A','r':'R','det':'DET','prep':'PREP','preposition':'PREP'}
RU=dict(zip('абвгдеёжзийклмнопрстуфхцчшщъыьэюя',['a','b','v','g','d','e','jo','zh','z','i','j','k','l','m','n','o','p','r','s','t','u','f','h','c','ch','sh','shch','-','y','','e','ju','ja']))
def data(o):return json.dumps(o,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(p): 
 with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def verified_db(p,expected):
 if digest(p)!=expected:raise ValueError('unregistered database revision')
 c=sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.row_factory=sqlite3.Row;return c
def records(c,sql,*args):return [dict(x) for x in c.execute(sql,args)]
def bucket(v):
 h=2166136261
 for ch in v:h=((h^ord(ch))*16777619)&0xffffffff
 return '%02x'%(h%256)
def alias(s):
 s=unicodedata.normalize('NFC',s.lower());s=''.join(RU.get(c,c) for c in s).replace('ß','ss')
 return re.sub('[^a-z0-9]','',unicodedata.normalize('NFD',s))
def verdict(status,why,**extra):return dict(status=status,reason=why,**extra)
def unsure(why,**extra):return verdict('insufficient_evidence',why,**extra)
def address(path,j):return {'shard':path,'ordinal':j}
def matches(a,b):return a['shard']==b['shard'] and a['ordinal']==b['ordinal']
def canonical_pos(p):return POS.get(p,p)
def distinct(x):return list(dict.fromkeys(x))
# Each version has different locator/reading semantics; never merge just by spelling.
CFG=[
 ('r22','derivative_reading_r22','lang','root','child_reading',None,'parent_membership','derivative_search_locator_r22'),
 ('r23','derivative_definition_reading_r23','lang','root','id','child_pos','d423_parent_id','derivative_definition_locator_r23'),
 ('r24','derivative_reading_r24','language','family','id','child_POS','parent_D423','derivative_lookup_r24'),
 ('r25','derivative_context_reading_r25','language','family','id','child_pos','parent_D423','derivative_context_addr_r25'),
 ('r26','scoped_chain_r26','language','target_family','id','child_pos','oldest_D423_parent','scoped_chain_locator_r26')]
def pos22(l,s):
 if l=='ru':return s.split('-')[1]
 if '%' in s:return {'1':'N','2':'V','3':'A','4':'R','5':'A'}.get(s.split('%')[1][0])
 return None
def sidecar(path,app_id,protected,v5):
 p=Path(path)
 if p.is_symlink() or p.resolve() in protected or p.resolve().is_relative_to(Path(v5).resolve()):raise ValueError('read-only input or v5 path cannot be a sidecar')
 fresh=not p.exists()
 if fresh:os.close(os.open(p,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600))
 else:
  chk=sqlite3.connect(p.resolve().as_uri()+'?mode=ro',uri=True)
  try:
   if chk.execute('pragma application_id').fetchone()[0]!=app_id:raise ValueError('refusing non-owned SQLite; choose a new dedicated sidecar')
  finally:chk.close()
 db=sqlite3.connect(p)
 if fresh:db.execute('pragma application_id='+str(app_id))
 return db
class Engine:
 def __init__(self,r28,d423,v5,cache=None,resources=None):
  self.q=verified_db(r28,R28);self.d=verified_db(d423,D423);self.root=Path(v5);self.resources=resources or {}
  lock=Path(__file__).with_name('v5-source-lock.json');assert digest(lock)==LOCK;self.lock=json.loads(lock.read_text())
  self.cache=None;self.protected={Path(r28).resolve(),Path(d423).resolve()}
  if cache:
   self.cache=sidecar(cache,0x44564331,self.protected,self.root);self.cache.execute('create table if not exists local_candidate_cache(k text primary key,axis text not null, payload text not null)');self.cache.commit()
  self.rule=sha((METHOD+R28+D423+digest(__file__)+digest(Path(__file__).with_name('probe.py'))+digest(Path(__file__).with_name('automatic.py'))+digest(Path(__file__).with_name('prepared.py'))).encode())
 def close(self):
  if getattr(self,'prepared',None):
   for _,_,c in self.prepared.ds.values():c.close()
  self.q.close();self.d.close()
  if self.cache:self.cache.close()
 def cached(self,axis,key,fn):
  k=sha(data([axis,self.rule,key]).encode())
  if self.cache:
   row=self.cache.execute('select payload from local_candidate_cache where k=?',(k,)).fetchone()
   if row:return json.loads(row[0]),True
  v=fn()
  if self.cache:
   self.cache.execute('insert or replace into local_candidate_cache values(?,?,?)',(k,axis,data(v)));self.cache.commit()
  return v,False
 def family(self,k):
  rs=records(self.q,'select * from family where id=? or form=?',k,k)
  return rs[0] if len(rs)==1 else None
 def readshard(self,path):
  if path.startswith('members/'):
   r=self.q.execute('select base_blob,live_blob from v5_evidence_shard where path=?',(path,)).fetchone();ok=list(r) if r else []
  else:ok=self.lock.get(path,[])
  if not ok:raise ValueError('unregistered shard path')
  st=(self.root/path).stat();return self._blob(path,tuple(ok),(st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns))
 @lru_cache(maxsize=6)
 def _blob(self,path,allowed,identity):
  b=(self.root/path).read_bytes();h=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()
  if h not in allowed:raise ValueError('v5 shard changed: '+path)
  return json.loads(gzip.decompress(b))
 def flat(self,path):
  if not re.fullmatch(r"members/(en|it|es|fr|de|ru)/[a-f0-9]{2}\.json\.gz",path):raise ValueError("invalid member shard")
  st=(self.root/path).stat();return self._flat(path,(st.st_ino,st.st_size,st.st_mtime_ns,st.st_ctime_ns))
 @lru_cache(maxsize=3)
 def _flat(self,path,identity):
  if not re.fullmatch(r'members/(en|it|es|fr|de|ru)/[a-f0-9]{2}\.json\.gz',path):raise ValueError('invalid member shard')
  return [(f,v) for f,rows in self.readshard(path).items() for v in rows]
 def at(self,a,l):
  sh=a['shard'];j=a['ordinal']
  if not sh.startswith('members/'+l+'/') or type(j)!=int or j<0:raise ValueError('address/language mismatch')
  z=self.flat(sh)
  if j>=len(z):raise ValueError('ordinal outside shard')
  return z[j]
 def search(self,z):
  l=z['lang'];off=z.get('offset',0);limit=z.get('limit',30)
  if type(off)!=int or type(limit)!=int or off<0 or not 1<=limit<=500:raise ValueError('pagination: offset >=0, limit 1..500')
  if 'v5_family' in z:ids=[z['v5_family']]
  else:
   a=alias(z['element']);ids=self.readshard('aliases/'+bucket(a)+'.json.gz').get(a,[]) if a else []
  out=[];total=0
  for f in distinct(ids):
   sh='members/'+l+'/'+bucket(f)+'.json.gz'
   for j,(ff,r) in enumerate(self.flat(sh)):
    if ff!=f or ('word' in z and r['word']!=z['word']):continue
    if off<=total<off+limit:out.append(dict(word=r['word'],lemma_id=r['lemma_id'],v5_family=ff,address=address(sh,j),status='search_candidate'))
    total+=1
  return dict(rows=out,total=total,next_offset=off+limit if off+limit<total else None,semantic_filter_applied=False)
 def dcard(self,mid):
  rr=records(self.d,"select id,family,language,word,sense,original_pos,gloss,locator,formal_chain,semantic_chain,correspondence_form,correspondence_status,chain_status from record_path where id=? and active=1 and disposition='catalogue'",mid)
  if not rr:return None
  return rr[0]
 def discover(self,z,f):
  l=z['lang'];w=z['word'];a=[]
  for b in records(self.q,'select * from reviewed_derivative_route where family=? and language=? and word=?',f,l,w):
   v=self.dcard(b['membership_id'])
   if v:a.append(dict(kind='derivative',sense=v['sense'],pos=canonical_pos(v['original_pos']),evidence_ref=v['id'],meaning=v['gloss'],source='D423'))
  for ver,t,lc,fc,sc,pc,anc,lt in CFG:
   for v in records(self.q,f'select * from {t} where {lc}=? and {fc}=? and child=?',l,f,w):
    a.append(dict(kind='derivative',sense=v[sc],pos=v[pc] if pc else pos22(l,v[sc]),source=ver,evidence_ref=v[sc]))
  for v in records(self.q,'select c.id,c.pos,c.target_synset,r.scope from candidate c left join reading_status r using(id) where family=? and lang=? and lemma=?',f,l,w):
   a.append(dict(kind='primary',sense='primary:'+str(v['id']),pos=canonical_pos(v['pos']),target_scope=v['scope'] or v['target_synset'],evidence_ref=v['id']))
  return a
 def derivative(self,z,f):
  l,w,po,s=z['lang'],z['word'],z['pos'],z['sense'];ad=z.get('address');found=[]
  for a in self.discover(z,f['id']):
   if a['kind']=='derivative' and a['sense']==s and a['pos']==po:found.append(a)
  if len(found)!=1:return unsure('no unique approved reading at the requested family, spelling, POS and sense')
  a=found[0]
  if a['source']=='D423':
   v=self.dcard(a['evidence_ref'])
   if ad:return unsure('D423 membership is established, but this particular v5 search edge has no D423 address binding',protected_membership=v['id'])
   return verdict('confirmed','protected D423 membership for this reading',record=v['id'],sense=s,pos=po,source_address=v['locator'],etymology=v['formal_chain'],form=v['correspondence_form'],semantic_bridge=v['semantic_chain'],meaning=v['gloss'],prior_evidence_status=[v['correspondence_status'],v['chain_status']])
  ver,t,lc,fc,sc,pc,anc,lt=next(v for v in CFG if v[0]==a['source'])
  v=records(self.q,f'select * from {t} where {lc}=? and {fc}=? and child=? and {sc}=?',l,f['id'],w,s)[0];p=self.dcard(v[anc])
  if not p or p['family']!=f['id'] or p['language']!=l:return unsure('missing compatible protected parent')
  if ver=='r22':aa=records(self.q,f'select shard,child_ordinal as ordinal,parent_ordinal from {lt} where lang=? and root=? and child_reading=?',l,f['id'],s)
  else:aa=records(self.q,f'select shard,child_ordinal as ordinal,parent_ordinal from {lt} where id=?',s)
  if ad and not any(matches(ad,a) for a in aa):return unsure('word is reviewed, but not at this v5 address')
  take=aa if not ad else [a for a in aa if matches(a,ad)]
  for a0 in take:
   search_family,child=self.at(a0,l);p_f,p_row=self.at(address(a0['shard'],a0['parent_ordinal']),l)
   if child['word']!=w or search_family!=p_f:return unsure('stored child/parent address mismatch')
   if ver!='r26' and p_row['word']!=p['word']:return unsure('stored producing lemma differs from the approved anchor')
  return verdict('confirmed','scoped research reading, not general approval of its search family',record=v,protected_anchor=p,addresses=take,kind='binary_derivative_membership')
 def primary(self,z,f):
  s=z['sense']
  if not s.startswith('primary:') or not s[8:].isdigit():return unsure('use the exact candidate reading handle from discover')
  i=int(s[8:]);rs=records(self.q,'select c.*,k.disposition,k.reason,k.action_to_advance from candidate c join final_key_ledger k using(id) where c.id=? and c.family=? and c.lang=? and c.lemma=?',i,f['id'],z['lang'],z['word'])
  if not rs or canonical_pos(rs[0]['pos'])!=z['pos']:return unsure('primary candidate identity/POS mismatch')
  row=rs[0];stored=records(self.q,'select * from reading_status where id=?',i)
  req=z.get('target_scope');scope=stored[0]['scope'] if stored else row['target_synset']
  if req and req!=scope:return unsure('requested target reading does not match the scoped primary record')
  obj=dict(record=row,scope=scope,formal_and_equivalence_evidence=stored,applicability=records(self.q,'select * from pos_applicability where family=? and lang=? and pos=?',f['id'],z['lang'],row['pos']))
  if row['disposition']=='incompatible_in_scoped_evidence':return verdict('incompatible','only the indexed candidate reading is incompatible; not a word-wide exclusion',**obj)
  if not stored:return unsure(row['reason'],**obj)
  return verdict('confirmed','frozen form and bidirectional equivalence for this scoped reading; frequency gate is separate',**obj)
 def witness(self,z):
  typ=z['kind'];f,w,l,t=z['family'],z['word'],z['lang'],z['target']
  if typ=='donor':
   rs=records(self.q,'select d.*,e.first_scope,e.second_scope from donor_witness_guard d join independently_distinct_etymon e using(family,first_source_ordinal,second_source_ordinal) where d.family=?',f);idx=z['donor_ordinals']
   for x in rs:
    if idx!=[x['first_source_ordinal'],x['second_source_ordinal']] or t!='same_immediate_donor':continue
    ev=self.readshard(x['source_relpath'])[f]['relation_evidence'];a,b=ev[idx[0]],ev[idx[1]]
    if (a['language'],a['word'],b['word'])==(l,w,z.get('other_word')):return verdict('incompatible','the two cited donor witnesses in the specified readings are distinct; neither lemma is excluded',address=[x['source_relpath'],idx],readings=[x['first_scope'],x['second_scope']],scope='donor_witness_only')
   return unsure('no exact protected witness pair')
  ad=z['address'];ff,r=self.at(ad,l);j=ad['ordinal'];sh=ad['shard']
  if ff!=f or r['word']!=w:return unsure('wrong search family or word at address')
  if typ=='source_witness':
   g=records(self.q,'select * from sense_guard_r20 where shard=? and ordinal=? and family=? and lemma_id=?',sh,j,f,r['lemma_id'])
   return unsure('source-specific caution, not a word-wide negative',guards=[v for v in g if v['source_record'].split(';')[0]==z.get('source_record')],claim_target=t)
  ci,ei=z['component'],z['evidence']
  for ver,sc in [('r27','independent_reference_sense'),('r28','reference_source')]:
   g=records(self.q,f'select * from scoped_false_friend_{ver} where shard=? and ordinal=? and component_ordinal=? and evidence_ordinal=?',sh,j,ci,ei)
   if g and g[0][sc]==t:
    return verdict('incompatible','this exact literal component on the recorded inflection cannot establish the named root; other readings and paths remain searchable',scope='witness_only',source=g[0],search_component=r['components'][ci]['evidence'][ei]['path'])
  return unsure('no address/sense-specific exclusion')
 def run(self,z,frequency=None):
  if z.get('lang') not in LANG:raise ValueError('unsupported language')
  kind=z['kind']
  if kind=='verify':
   from automatic import auto
   return auto(self,z,frequency)
  if kind=='frequency':
   from frequency import lexical_profile
   zkey=[digest(Path(__file__).with_name('frequency.py')),z['lang'],z['word'],frequency.token(z['lang'],'rank_ipm') if frequency else 'base']
   v,h=self.cached('frequency_profile',zkey,lambda:lexical_profile(self,z['lang'],z['word'],frequency))
   return dict(v,frequency_cache_hit=h)
  if kind=='inventory':
   result=dict(registered_shards=0,registered_members=0,verified_D423=0)
   a={tuple(x) for x in self.d.execute('select e.id,e.model,e.word,e.sense,m.family,m.language from entry e join model m on e.model=m.id')}
   b={tuple(x) for x in self.q.execute('select membership_id,model_id,word,sense_id,family,language from reviewed_derivative_route')}
   if a!=b or len(a)!=8188:raise ValueError('D423 mismatch')
   result['verified_D423']=len(a)
   for sh,n,h in self.q.execute('select path,N,route_order_sha256 from v5_evidence_shard'):
    result['registered_shards']+=1;result['registered_members']+=n
    if z.get('deep') is True:
     rows=self.readshard(sh);dig=hashlib.sha256();count=0
     for fid,members in rows.items():
      if not sh.endswith('/'+bucket(fid)+'.json.gz'):raise ValueError('wrong family bucket')
      for item in members:dig.update((fid+'\t'+item['lemma_id']+'\n').encode());count+=1
     if count!=n or dig.hexdigest()!=h:raise ValueError('member identity/order mismatch')
   if (result['registered_shards'],result['registered_members'])!=(1536,10078319):raise ValueError('incomplete release')
   result['checked_every_raw_member']=z.get('deep') is True
   return result
  if kind=='search':return self.search(z)
  if kind=='targets':return records(self.q,'select * from family where form=? or id=?',z['element'],z['element'])
  if kind in ('component','donor','source_witness'):
   if kind=='donor':self.readshard('families/'+bucket(z['family'])+'.json.gz')
   else:self.at(z['address'],z['lang'])
   result,hit=self.cached('semantic',z,lambda:self.witness(z));return dict(**result,cache_hit=hit,searchable=True,claim=z,methodology=METHOD,r28_sha256=R28)
  f=self.family(z['family'])
  if not f or z.get('target')!=f['target']:return unsure('target not registered or meaning differs; candidates remain searchable',registered=f)
  if kind=='discover':return self.discover(z,f['id'])
  if kind=='protected':
   rec=self.dcard(z['membership_id'])
   if not rec or (rec['family'],rec['language'],rec['word'],rec['sense'])!=(f['id'],z['lang'],z['word'],z['sense']):return unsure('protected scope mismatch')
   return verdict('confirmed','original protected D423 record; this lookup does not infer POS or bind a v5 address',scope='registry_membership_only',record=rec,pos_explicit=canonical_pos(rec['original_pos']) in ('N','V','A','R','PREP','DET'))
  if kind=='catalog':
   l=z['lang'];ws=set()
   for table,lc,fc,wc in [('reviewed_derivative_route','language','family','word'),('candidate','lang','family','lemma')]+[(t,lc,fc,'child') for ver,t,lc,fc,sc,pc,anc,lt in CFG]:
    ws.update(x[0] for x in self.q.execute(f'select distinct {wc} from {table} where {lc}=? and {fc}=?',(l,f['id'])))
   arr=[]
   for word in sorted(ws):
    if 'word' in z and z['word']!=word:continue
    for ref in self.discover(dict(z,word=word),f['id']):
     status='confirmed'
     if ref['kind']=='primary':
      v=self.q.execute('select disposition from final_key_ledger where id=?',(ref['evidence_ref'],)).fetchone()[0];status={'supported':'confirmed','incompatible_in_scoped_evidence':'incompatible'}.get(v,'insufficient_evidence')
     if ('pos' not in z or z['pos']==ref['pos']) and ('status' not in z or z['status']==status):arr.append(dict(ref,word=word,frozen_status=status))
   start=z.get('offset',0);n=z.get('limit',30)
   if type(start)!=int or type(n)!=int or start<0 or not 1<=n<=500:raise ValueError('invalid pagination')
   return dict(rows=arr[start:start+n],total=len(arr),next_offset=start+n if start+n<len(arr) else None,scope='r28 scoped catalogue only; full unfiltered search remains separate')
  if kind=='screen':
   page=self.search(z);layout={}
   for row in page['rows']:
    w=row['word']
    if w not in layout:layout[w]=self.discover(dict(z,word=w),f['id'])
    row['reading_choices']=layout[w]
   page['target_family']=f;page['scope']='choices are not blanket certification of a v5 route';return page
  if kind not in ('derivative','primary','probe','definition_witness'):raise ValueError('unknown kind')
  if not z.get('sense') or z.get('pos') not in ('N','V','A','R','PREP','DET'):return unsure('exact sense and POS required')
  if 'address' in z and self.at(z['address'],z['lang'])[1]['word']!=z['word']:return unsure('word/address mismatch')
  if kind=='primary' and 'address' in z:return unsure('primary observations use corpus/evidence addresses, not a v5 search ordinal')
  from probe import probe,source_version,definition_witness
  token=source_version(self,z) if kind in ('probe','definition_witness') else None
  fn=lambda:self.primary(z,f) if kind=='primary' else self.derivative(z,f) if kind=='derivative' else definition_witness(self,z,f) if kind=='definition_witness' else probe(self,z,f)
  v,h=self.cached('semantic',[z,token],fn)
  if h:
   for a0 in v.get('addresses',[]):self.at(a0,z['lang'])
  out=dict(**v,semantic_cache_hit=h,target=f,claim=z,methodology=METHOD,r28_sha256=R28,external_source_versions=token,searchable=True)
  if kind=='primary' and v.get('record') and v['status']=='confirmed':
   from frequency import primary_gate
   corpora={r[0] for r in self.q.execute('select corpus from sense_frequency where id=? and target_scope=?',(v['record']['id'],v['scope']))};o,hh=self.cached('frequency',[digest(Path(__file__).with_name('frequency.py')),z,frequency.token(z['lang'],'reviewed_occurrences',corpora) if frequency else sha(data([[],[]]).encode())],lambda:primary_gate(self,z,v,frequency));out.update(o,frequency_cache_hit=hh)
  if frequency:
   x,hf=self.cached('lexical_frequency',[digest(Path(__file__).with_name('frequency.py')),z['lang'],z['word'],frequency.token(z['lang'],'rank_ipm')],lambda:frequency.lookup(z['lang'],z['word']))
   out.update(spelling_frequency=x,spelling_frequency_cache_hit=hf)
  return out
