"""Atomic new-family admission plus its national corpus matrix in the original frequency tables, using version-checked, scope-bounded packets. No scans of unrelated families."""
import collections,unicodedata,json,hashlib
from associative_selector_native import admit,store_result
norm=lambda w:unicodedata.normalize('NFC',w).lower()
def fill(c,fid,inventory,packet):
 canonical=json.dumps({l:sorted(set(norm(w) for w in ws)) for l,ws in inventory.items()},ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()
 if packet.get('verified_requested_sha256')!=hashlib.sha256(canonical).hexdigest():raise ValueError('unbound or changed requested spelling inventory')
 src={(l,f):(sid,b,rank) for sid,l,f,b,rank in c.execute('select s.id,s.language,s.file,s.git_blob,i.rank_rows from source30 s join r47_frequency_inventory i on i.lang=s.language and i.path=s.file')}
 assert src and len(src)==c.execute('select count(*) from source30').fetchone()[0],'outdated registry'
 P={}
 for a in packet['files']:
  k=(a['language'],a['file'])
  if k in P or k not in src or src[k][1]!=a['git_blob'] or src[k][2]!=a['rows']:raise ValueError('conflicting, stale or duplicate frequency source')
  P[k]=a
 if set(P)!=set(src):raise ValueError('not all registered national sources are covered')
 requested={l:{norm(w) for w in ws} for l,ws in inventory.items()};rows=list(c.execute('select distinct lang,word from unified_index_native_frequency_keys where family_id=?',(fid,)));added=0
 for l,w in rows:
  ids=[(sid,a) for (lang,f),a in P.items() if lang==l for sid in [src[lang,f][0]]]
  if not ids:raise ValueError('no sources for national language')
  c.execute('insert or ignore into freq_keys values(?,?)',(l,w))
  for sid,a in ids:
   old=c.execute('select ipm,observed_key,state from lexical_ipm where lang=? and word=? and source=?',(l,w,sid)).fetchone()
   if norm(w) not in requested.get(l,set()):
    if old is not None:continue
    raise ValueError('missing requested lemma coverage: '+l+':'+w)
   opts={}
   for rank,spelling,ipm in a['hits'].get(norm(w),[]):
    if norm(spelling)!=norm(w) or not (1<=rank<=a['rows']) or ipm<=0:raise ValueError('invalid frequency evidence')
    if spelling in opts and opts[spelling][0]!=ipm:raise ValueError('conflicting spelling values')
    opts[spelling]=(ipm,rank)
   if w in opts:act=w;state='exact_spelling'
   elif len(opts)==1:act=next(iter(opts));state='unique_normalized_spelling'
   elif opts:raise ValueError('ambiguous spelling needs explicit review')
   else:act=None;state='not_observed'
   values=(opts[act][0] if act is not None else None,act,state)
   if old is None:c.execute('insert into lexical_ipm values(?,?,?,?,?,?)',(l,w,sid,*values));added+=1
   elif old!=values:raise ValueError('incoming and existing corpus observations disagree')
 assert not c.execute('select 1 from unified_index_native_frequency_work_status where family_id=? and expected_lists!=checked_lists',(fid,)).fetchone()
 return {'lemmas':len(rows),'added_list_cells':added}
def admit_complete(c,case,info,inventory,packet):
 c.execute('savepoint family_frequency_atomic')
 try:
  result,added=admit(c,case,info)
  coverage=None
  if added:
   for alias in info.get('frequency_aliases',[]):
    if not alias.get('proof') or not c.execute('select 1 from entry e join model m on e.model=m.id where e.id=? and m.family=? and m.language=?',(alias['entry'],case['id'],alias['lang'])).fetchone():raise ValueError('unlinked orthographic variant')
    c.execute('insert into native_orthographic_lexeme_variant values(?,?,?,?,?)',(case['id'],alias['entry'],alias['lang'],alias['word'],alias['proof']))
    c.execute('insert or ignore into candidate_frequency_work_order values(?,?,?)',(case['id'],alias['lang'],alias['word']))
   coverage=fill(c,case['id'],inventory,packet);store_result(c,case,result)
  c.execute('release family_frequency_atomic');return result,added,coverage
 except BaseException:
  c.execute('rollback to family_frequency_atomic');c.execute('release family_frequency_atomic');raise
