"""Explicit human judgements, in a separate local-only, opt-in registry (never imported into D423/r28).
Citations address bytes of operator-authorized, immutable local evidence. No evidence text stored."""
import time
from engine import *
DER=('etymology','permitted_form','meaning_link')
PRI=('etymology','permitted_form','primary_morphology','meaning_forward','meaning_reverse','applicable_pos')
def key(z):
 keys=('kind','family','target','lang','word','pos','sense','address','base_candidate_id','target_scope')
 return {k:z[k] for k in keys if k in z}
class ReviewStore:
 def __init__(self,db,root,engine):
  self.root=Path(root).resolve();self.e=engine;self.version=sha((engine.rule+digest(__file__)).encode());p=Path(db)
  self.db=sidecar(p,0x44565231,engine.protected,engine.root);self.db.execute('create table if not exists local_review(k text primary key, revision text,method text,packet text)')
 def check_sources(self,packet):
  for v in packet['sources']:
   p=(self.root/v['file']).resolve()
   if not p.is_relative_to(self.root) or not p.is_file() or digest(p)!=v['sha256']:raise ValueError('local reviewed source changed/unavailable')
   off,n=v['offset'],v['length']
   if type(off)!=int or type(n)!=int or off<0 or not 1<=n<=1048576 or off+n>p.stat().st_size:raise ValueError('invalid source coordinates')
   with p.open('rb') as fp:fp.seek(off);actual=sha(fp.read(n))
   if actual!=v['excerpt_sha256']:raise ValueError('review locator content mismatch')
 def validate_claim(self,c):
  if c['kind'] not in ('local_derivative','local_primary') or not c['sense'].startswith('local:') or not c['sense'][6:] or c['lang'] not in LANG:raise ValueError('local scoped claim required')
  if c['pos'] not in ('N','V','A','R','PREP') or not all(isinstance(c.get(k),str) and c[k].strip() for k in ('target','family','word')):raise ValueError('incomplete local scope')
  f=self.e.family(c['family'])
  if not f:
   if not re.fullmatch('local:[a-z0-9_:-]{1,100}',c['family']):raise ValueError('unknown target must use local namespace')
  elif f['target']!=c['target'] or f['id']!=c['family']:raise ValueError('protected family target mismatch')
  if c['kind']=='local_derivative':
   if 'address' not in c or self.e.at(c['address'],c['lang'])[1]['word']!=c['word']:raise ValueError('word not at specified address')
  elif c['pos'] not in ('N','V'):raise ValueError('primary only N/V')
 def register(self,packet):
  c=packet['claim'];self.validate_claim(c)
  if key(c)!=c:raise ValueError('extra fields not part of exact claim')
  if not packet.get('reviewer','').strip() or not packet.get('sources') or packet.get('methodology')!=METHOD:raise ValueError('named reviewer, source and exact methodology required')
  # Reserved protected decisions cannot be reversed or silently overwritten. Query those using the standard modes.
  protected=self.e.d.execute('select 1 from record_path where language=? and family=? and word=?',(c['lang'],c['family'],c['word'])).fetchone()
  existing=self.e.discover(c,c['family'])
  past=self.e.d.execute('select 1 from stage02_route where label_language=? and spelling=? and (family=? or current_family=?)',(c['lang'],c['word'],c['family'].rsplit(':',1)[-1],c['family'])).fetchone()
  if protected or existing or past:
   base=c.get('base_candidate_id')
   if c['kind']!='local_primary' or not base or not c.get('target_scope'):raise ValueError('protected scope: cannot replace existing decisions')
   prior=self.e.q.execute('select c.target_synset,k.disposition from candidate c join final_key_ledger k using(id) where c.id=? and c.family=? and c.lang=? and c.lemma=? and c.pos=?',(base,c['family'],c['lang'],c['word'],c['pos'].lower())).fetchone()
   if not prior or prior[1]!='frequency_not_demonstrated' or prior[0]!=c['target_scope'] or any(x['kind']=='derivative' for x in existing):raise ValueError('local supplements permitted only for an exact unresolved frequency-only primary, not an established decision or protected derivative')
  if c['kind']=='local_derivative':
   a=c['address'];fid,member=self.e.at(a,c['lang'])
   if any(self.e.q.execute('select 1 from '+table+' where shard=? and ordinal=?',(a['shard'],a['ordinal'])).fetchone() for table in ('scoped_false_friend_r27','scoped_false_friend_r28','sense_guard_r20')) or self.e.q.execute('select 1 from donor_witness_guard where family=?',(fid,)).fetchone():raise ValueError('guarded route; do not use as sole support for local membership')
  req=DER if c['kind']=='local_derivative' else PRI
  findings=packet['criteria'];ss={s['id'] for s in packet['sources']}
  if len(ss)!=len(packet['sources']) or set(findings)!=set(req):raise ValueError('criteria or evidence IDs not complete')
  for k in req:
   v=findings[k]
   if v['status'] not in ('pass','fail','unresolved') or not v['reason'].strip() or not v['refs'] or not set(v['refs'])<=ss:raise ValueError('each criterion needs an attributed reason and existing locators')
  self.check_sources(packet);j=data(packet);h=sha(j.encode());k=sha(data(c).encode())
  old=self.db.execute('select revision from local_review where k=?',(k,)).fetchone()
  if old and old[0]!=h:raise ValueError('conflicting judgement; not replacing an existing record')
  self.db.execute('insert or ignore into local_review values(?,?,?,?)',(k,h,self.version,j));self.db.commit();return {'registered':True,'revision':h,'authority':'local_human_review'}
 def resolve(self,c,freq):
  self.validate_claim(c);k=sha(data(key(c)).encode());r=self.db.execute('select revision,method,packet from local_review where k=?',(k,)).fetchone()
  if not r:return unsure('no local expert adjudication for this exact claim')
  if r[1]!=self.version:return unsure('implementation/methodology/verified baseline changed; local review not reused')
  p=json.loads(r[2]);self.check_sources(p);fs=p['criteria'];stat='incompatible' if any(v['status']=='fail' for v in fs.values()) else 'confirmed' if all(v['status']=='pass' for v in fs.values()) else 'insufficient_evidence'
  out=dict(status=stat,authority='local_human_review__not_D423',reviewer=p['reviewer'],criteria=fs,source_coordinates=p['sources'],revision=r[0],claim=key(c),searchable=True)
  if stat=='confirmed' and c['kind']=='local_primary':
   from decimal import Decimal
   obs=freq.observations(c['lang'],c['word'],c['pos'],c.get('target_scope',c['sense'])) if freq else [];thr=3 if c['pos']=='N' else .5
   out.update(status='confirmed' if any(Decimal(v['lower_ipm'])>=Decimal(str(thr)) for v in obs) else 'insufficient_evidence',threshold_ipm=thr,local_scope_evidence=obs,form_attested_by_reviewer=True,chain_decision='not_computed')
  return out
