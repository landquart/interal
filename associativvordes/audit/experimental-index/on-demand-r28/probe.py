"""Conservative fresh derivation proof; not a probabilistic classifier, no online service."""
from engine import *
import xml.etree.ElementTree as ET,zipfile,bz2
WIK={'de':'e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520','en':'4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99','fr':'224fce45865bad43c4f43f11d0f6fc84e044ffda8407c549609639cfc7d38cc7','es':'b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427','it':'edfb787898b80c6ed20db5601741c8d42ad6f59c1c618e396ab34c702a448b63','ru':'86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'}
FIX={'ruwordnet':'8bdd17f77a8bc1198a3801017ed7a30a47bd25c06a483a2fc99b292584f1c8cd','glemm':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'}
LANG3={'de':'deu','en':'eng','es':'esp','fr':'fra','it':'ita','ru':'rus'}
@lru_cache(maxsize=40)
def _check(path,identity,expected):
 if digest(path)!=expected:raise ValueError('source revision mismatch: '+Path(path).name)
 return expected
def check(p,h):
 p=Path(p).resolve();s=p.stat();return _check(str(p),(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns),h)
def source_version(engine,z):
 res=engine.resources
 l=z['lang'];out={}
 from prepared import pdb
 def verified(k,p,h):return h if pdb(engine,k,l) is not None else check(p,h)
 if res.get('kaikki'):out['kaikki']=verified('kaikki',Path(res['kaikki'])/(l+'.gz'),WIK[l])
 for k in FIX:
  if res.get(k):out[k]=verified(k,res[k],FIX[k]) if k!='ruwordnet' or l=='ru' else FIX[k]
 # Optional local MorphyNet is checked against the R28 per-language SHA before use; version is the pinned release.
 if res.get('morphynet'):
  row=engine.q.execute('select source_file,source_sha256 from six_language_morphynet_r18 where lang=?',(l,)).fetchone()
  out['morphynet']=verified('morphynet',Path(res['morphynet'])/row[0],row[1])
 return out
def nfc(s):return unicodedata.normalize('NFC',s)
def unaccent_ru(s):return nfc(s.replace('\u0301',''))
def trim(s):return s.strip().rstrip('.').lower().strip()
@lru_cache(maxsize=16)
def heads(prefix,l,words):
 out={w:[] for w in words};need=[w.encode() for w in words]
 with gzip.open(Path(prefix)/(l+'.gz'),'rb') as f:
  for ln,b in enumerate(f,1):
   if not any(w in b for w in need):continue
   o=json.loads(b);w=o.get('word')
   if w in out and o.get('lang_code')==l:
    ss=[(v['id'],v['glosses'][-1]) for v in o.get('senses',[]) if v.get('id') and v.get('glosses') and not(v.get('form_of') or v.get('alt_of') or set(v.get('tags',[]))&{'obsolete','archaic','form-of','abbreviation','alternative','no-gloss'})]
    if ss:out[w].append((canonical_pos(o.get('pos')),ln,ss,o.get('etymology_templates',[]),o.get('etymology_text','')))
 return out
def cached_heads(e,l,words):
 # Compact local memo per checked dictionary revision and exact headword; no redistribution.
 from prepared import pdb,unpack
 db=pdb(e,'kaikki',l)
 if db is not None:return {w:[unpack(row[0]) for row in db.execute('select entry from lex where w=? order by rowid',(w,))] for w in words}
 if not e.cache:return heads(e.resources['kaikki'],l,words)
 ans={};keys={w:sha(data(['lex_head',e.rule,[WIK[l],l,w]]).encode()) for w in words}
 for w,k in keys.items():
  r=e.cache.execute('select payload from local_candidate_cache where k=?',(k,)).fetchone()
  if r:ans[w]=json.loads(r[0])
 missing=tuple(sorted(set(words)-set(ans)))
 if missing:
  found=heads(e.resources['kaikki'],l,missing)
  for w in missing:
   ans[w]=found[w];e.cache.execute('insert or replace into local_candidate_cache values(?,?,?)',(keys[w],'lex_head',data(ans[w])))
  e.cache.commit()
 return ans
def explicit_affix(o,l,base,w):
 if not w.endswith(base) or w==base:return None
 pref=w[:-len(base)];tag=pref+'-';poss=set();spec=False
 for t in o[3]:
  a=t.get('args',{});name=t.get('name','')
  if a.get('1')!=l:continue
  if name in ('inh','bor','der','lbor','slbor','suffix','suf','back-form'):spec=True
  if name in ('af','affix','prefix','pre'):x,y=a.get('2',''),a.get('3','')
  elif name in ('ety','etymon') and a.get('2')==':af' and not a.get('5'):x,y=a.get('3',''),a.get('4','')
  else:continue
  poss.add((unaccent_ru(x.split('<')[0]).rstrip('-'),unaccent_ru(y.split('<')[0])))
 # Check prose on the actual immediate formation, not incidental ancestor trees.
 tail=o[4].split('\n')[-1].lower()
 if spec or re.search(r'\bor\b|perhaps|possibly|uncertain|disputed|back.formation',tail):return None
 return pref if poss=={(pref,base)} else None
@lru_cache(maxsize=24)
def ru_pair(file,parentid,pname,childid,cname):
 pp=cc=None;other=set()
 for _,e in ET.iterparse(file,events=('end',)):
  if e.tag!='sense' or e.find('derived_from') is None:continue
  w=e.get('name','').lower();id=e.get('id')
  if id==parentid:pp=w==pname and any(z.get('id')==childid and z.get('name','').lower()==cname for z in e.findall('derived_from/sense'))
  if id==childid:cc=w==cname and any(z.get('id')==parentid and z.get('name','').lower()==pname for z in e.findall('derived_from/sense'))
  if w==cname:other.add(id)
  e.clear()
 return bool(pp and cc),other
@lru_cache(maxsize=24)
def grow(file,l,n):
 with zipfile.ZipFile(file) as z, z.open('GLeMM/'+LANG3[l]+'/defs.tsv.bz2') as b,bz2.BZ2File(b) as f:
  for line,t in enumerate(f,1):
   if line==n:return t.decode().rstrip('\r\n').split('\t')
 return []
def formal(e,l,a,pa,p,w,pp,cp):
 sh=a['shard'];i=a['ordinal'];j=pa
 parent=e.at(address(sh,j),l);child=e.at(a,l)
 if parent[0]!=child[0] or parent[1]['word']!=p or child[1]['word']!=w:return None
 pids=(child[1]['lemma_id'],parent[1]['lemma_id'])
 if e.q.execute('select 1 from weak_inflection_witness where language=? and surface_family_id=? and lemma_id in (?,?)',(l,child[0],*pids)).fetchone():return None
 r=e.q.execute('select * from exact_ru_derivation_r17 where shard=? and child_ordinal=? and parent_ordinal=?',(sh,i,j)).fetchone()
 cv={'ADJ':'A','VERB':'V','NOUN':'N','ADV':'R','J':'A'}
 if r and (r['child_lemma_id'],r['parent_lemma_id'])==pids and (cv.get(r['child_POS_in_source']),cv.get(r['parent_POS_in_source']))==(cp,pp):return dict(source='UDer:DerivBase.Ru',child=r['external_child_id'],parent=r['external_parent_id'])
 if 'morphynet' not in e.resources:return None
 row=e.q.execute('select source_file,source_sha256 from six_language_morphynet_r18 where lang=?',(l,)).fetchone();path=Path(e.resources['morphynet'])/row[0];seen=[]
 from prepared import pdb
 db=pdb(e,'morphynet',l)
 if db is not None:
  seen=[(n,cv.get(b,b),cv.get(c,c)) for n,b,c in db.execute('select n,pp,cp from morph where p=? and w=? order by n',(p,w))]
  if seen and {(b,c) for n,b,c in seen}=={(pp,cp)}:return dict(source='MorphyNet',source_sha256=row[1],row=seen[0][0])
  return None
 check(path,row[1])
 import csv
 with path.open(encoding='utf-8') as f:
  for n,t in enumerate(csv.reader(f,delimiter='\t'),1):
   if len(t)>=4 and t[:2]==[p,w]:seen.append((n,cv.get(t[2],t[2]),cv.get(t[3],t[3])))
 if seen and {(b,c) for n,b,c in seen}=={(pp,cp)}:return dict(source='MorphyNet',source_sha256=row[1],row=seen[0][0])
 return None
def probe(e,z,f):
 l,w,cp=z['lang'],z['word'],z['pos'];a=z.get('address');anchor=e.dcard(z.get('parent_id',''))
 if not(a and anchor and anchor['family']==f['id'] and anchor['language']==l):return unsure('requires an exact v5 address and a protected active parent in the same target family and language')
 if not e.q.execute('select 1 from reviewed_derivative_route where membership_id=? and sense_id=? and model_id is not null',(anchor['id'],anchor['sense'])).fetchone():return unsure('not an approved model-bearing parent')
 if z.get('parent_sense')!=anchor['sense']:return unsure('incorrect parent sense ID')
 p,pp=anchor['word'],canonical_pos(anchor['original_pos']);j=z.get('parent_ordinal')
 if type(j)!=int or j<0:return unsure('parent ordinal required')
 if w==p or not anchor['formal_chain'] or not anchor['semantic_chain']:return unsure('unanchored or cyclic formation')
 bans=records(e.q,'select limitation,evidence from etymology_direction_guard_r26 where lang=? and intermediate=? and candidate=?',l,p,w)
 if bans:return unsure('immediate formation is contested; do not bypass this guard',guards=bans)
 existing=records(e.d,'select id,active,disposition from record_path where language=? and family=? and word=?',l,f['id'],w)
 hist=records(e.d,'select id,old_status,current_disposition from stage02_route where label_language=? and spelling=? and (family=? or et_family=? or current_family=?)',l,w,f['id'].rsplit(':',1)[-1],f['id'].rsplit(':',1)[-1],f['id'])
 if hist:return unsure('historical D423 scope preserved; do not reactivate or reject by a new automatic rule',historical_refs=hist)
 if existing:return unsure('protected child already has scoped D423 history: use discover, do not assign another sense through this rule',protected_refs=existing)
 for table in ('scoped_false_friend_r27','scoped_false_friend_r28'):
  if e.q.execute(f'select 1 from {table} where shard=? and ordinal=?',(a['shard'],a['ordinal'])).fetchone():return unsure('potential competing component interpretation; review the separate witness before automation')
 ff,_=e.at(a,l)
 if e.q.execute('select 1 from donor_witness_guard where family=?',(ff,)).fetchone() or e.q.execute('select 1 from sense_guard_r20 where shard=? and ordinal=?',(a['shard'],a['ordinal'])).fetchone():return unsure('donor collision or guarded source address; no automatic propagation')
 path=formal(e,l,a,j,p,w,pp,cp)
 if not path:return unsure('no exact, directed and POS-compatible parent at the same v5 address group')
 if 'kaikki' not in e.resources:return unsure('missing local lexicographic evidence',formal_path=path)
 hs=cached_heads(e,l,tuple(sorted({w,p})));ch=[x for x in hs[w] if x[0]==cp];ph=[x for x in hs[p] if x[0]==pp]
 if len(ch)!=1 or len(ch[0][2])!=1 or not ph:return unsure('new automatic rule requires one attested child sense at this POS; absence or polysemy is not a negative',formal_path=path)
 child_id,gloss=ch[0][2][0];prefix=explicit_affix(ch[0],l,p,w)
 if not prefix:return unsure('dictionary does not unambiguously identify this prefix and this named immediate base')
 # Already adjudicated negative of the same GLeMM source row takes precedence.
 if z['sense'].startswith('GLeMM2:'):
  prior=e.q.execute('select status,reason,parent_d423 from derivative_scope_ledger_r24 where source_row_id=?',(z['sense'],)).fetchone()
  if prior and prior[0]=='incompatible_for_this_parent_reading' and prior[2]==anchor['id']:return unsure('this source reading already has a scoped exclusion; use exact-row review',prior_reason=prior[1])
 retained=anchor['correspondence_form'];refs={};reading=None;sem=None
 if l=='ru' and 'ruwordnet' in e.resources and z['sense'].startswith('RuWordNet:'):
  src=z['sense'].split(':',1)[1];pr=z.get('parent_source_reading','')
  if not(re.fullmatch(r'\d+-'+cp+r'-\d+',src) and re.fullmatch(r'\d+-'+pp+r'-\d+',pr)):return unsure('RuWordNet sense/POS mismatch')
  piv=records(e.q,"select distinct retained_form from derivative_reading_r22 where lang='ru' and root=? and parent_membership=? and parent_reading=?",f['id'],anchor['id'],pr)
  if len(piv)!=1:return unsure('no D423-to-exact-RuWordNet parent-reading crosswalk')
  retained=piv[0]['retained_form']
  from prepared import pdb,rurows
  db=pdb(e,'ruwordnet',l)
  if db is not None:
   left=dict(rurows(db,p));right=dict(rurows(db,w));oth=set(right);ok=[src,w] in left.get(pr,[]) and [pr,p] in right.get(src,[])
  else:ok,oth=ru_pair(e.resources['ruwordnet'],pr,p,src,w)
  if not ok or {s for s in oth if '-'+cp+'-' in s}!={src}:return unsure('reciprocal named lexical relation or unique relevant entry not established')
  # Narrow lexical semantics of privative adjective: prefix alone never authorizes a semantic result.
  if not (prefix=='без' and pp==cp=='A' and re.search(r'\b(without|lacking|devoid|unavoidable)\b|not up for',gloss,re.I)):return unsure('no implemented explicit semantic bridge for this formation')
  sem='privative adjective: specific child and parent senses are linked in RuWordNet, and the unique native entry documents negation/lack';reading=src;refs['ruwordnet']=[pr,src]
 else:
  if not('glemm' in e.resources and re.fullmatch(r'GLeMM2:'+l+r':\d+',z['sense'])):return unsure('exact native GLeMM definition row and local snapshot required')
  n=int(z['sense'].rsplit(':',1)[1]);v=get_grow(e,l,n)
  if len(v)!=9 or v[:4]!=[p,pp,w,cp]:return unsure('definition row does not name this base/child/POS pair')
  if len(ph)!=1 or len(ph[0][2])!=1 or trim(ph[0][2][0][1])!=trim(anchor['gloss']):return unsure('the unique dictionary parent reading must match the protected parent gloss exactly')
  # Deliberately closed, grammatical templates. No substring, score or general semantic similarity.
  patterns={'en':{'re':['to '+p+' again',p+' again'],'non':['not '+p],'un':['not '+p]},'fr':{'re':[p+' à nouveau',p+' de nouveau'],'ré':[p+' à nouveau',p+' de nouveau']},'es':{'re':[p+' de nuevo']},'it':{'ri':[p+' di nuovo']},'de':{'un':['nicht '+p]},'ru':{}}
  if trim(v[7]) not in patterns[l].get(prefix,[]):return unsure('definition is not a supported exact relational template; individual reading requires review')
  sem='attested relation to sole matched base reading: '+prefix;reading=z['sense'];refs['glemm_row']=n;refs['definition_sha256']=sha(v[7].encode())
 if not retained or retained not in p or retained not in w:return unsure('no unchanged protected national segment in the named base and derived form')
 return verdict('confirmed','new on-demand scoped derivational proof; not a D423 decision',family=f['id'],word=w,pos=cp,sense=reading,child_dictionary_sense=child_id,child_gloss=gloss,addresses=[a,address(a['shard'],j)],protected_parent=anchor,etymology=dict(named_base=p,prefix=prefix,article_line=ch[0][1],formal_source=path),retained_form=retained,semantic_bridge=sem,source_coordinates=refs)
def definition_witness(e,z,f):
 l,s=z['lang'],z['sense'];cfg=e.resources
 if 'glemm' not in cfg or not re.fullmatch('GLeMM2:'+l+':\\d+',s):return unsure('requires original checked GLeMM row')
 found=e.q.execute('select parent_d423,status,reason from derivative_scope_ledger_r24 where source_row_id=?',(s,)).fetchone()
 if not found or found[1]!='incompatible_for_this_parent_reading':return unsure('no protected negative for this exact source row')
 p=e.dcard(found[0]);row=get_grow(e,l,int(s.rsplit(':',1)[1]));ad=z.get('address')
 if not p or p['family']!=f['id'] or p['language']!=l or p['sense']!=z.get('parent_sense') or len(row)!=9 or row[:4]!=[p['word'],canonical_pos(p['original_pos']),z['word'],z['pos']]:return unsure('source spelling/POS/target/parent sense mismatch')
 if not ad: return unsure('specific formal locator required')
 path=formal(e,l,ad,z.get('parent_ordinal'),p['word'],z['word'],row[1],z['pos'])
 if not path:return unsure('cannot resolve stated formal locator')
 return verdict('incompatible','only this GLeMM reading against the specified protected parent meaning',scope='exact_reading_pair',explanation=found[2],parent_id=p['id'],parent_sense=p['sense'],child_source_row=s,definition_sha256=sha(row[7].encode()),addresses=[ad,address(ad['shard'],z['parent_ordinal'])],formal_witness=path)

def get_grow(e,l,n):
 from prepared import pdb,growdb
 db=pdb(e,'glemm',l)
 return growdb(db,n) if db is not None else grow(e.resources['glemm'],l,n)
