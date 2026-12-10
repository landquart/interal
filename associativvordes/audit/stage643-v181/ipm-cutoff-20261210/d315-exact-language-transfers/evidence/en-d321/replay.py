"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='d86e57ff58c04ad42a6af668d75b2963fd91111c12094c277ddb8b61d3971847'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v314_effective_scope_formation'
cases={
'companionway\tnoun':(61481,'pan','Original Smyth s.v. COMPANION-WAY defines staircase or ladder-way, with exact early original use in Dana. Original Murray separate nautical companion sb.2 cites Dutch kompanje, Kilian 1598, and medieval provisioning cabin via Pantero-Pantera 1613. AHD independently gives the same immediate nautical route as probable, with surviving alternate ultimate provisioning-word formations. Contrast excludes automatic transfer from the direct person-word companio -ion branch, not the PAN family; proposed documentation only, no destructive exclusion.', ['https://www.gutenberg.org/cache/epub/26000/pg26000-images.html','https://www.gutenberg.org/cache/epub/2055/pg2055-images.html','https://wehd.com/18/Companion_sb2.html','https://ahdictionary.com/word/search.html?q=companionways']),
'fine\tverb':(24378,'fin','Original Century separately lists exact punitive verb with Shakespeare and distinguishes its money/settlement noun line from literal end/finish, while Anglo-Norman historical corpus gives fin noun settlements and payments under finis. Folger independently gives the exact Shakespeare phrase, Richard II 2.1, FTLN 0926. Broader verb may have crossed semantic paths; cannot reuse English finire/finio competitor evaluation for this exact PU reading, no binding to unregistered bare-finis monetary branch or change to V106 held pay sense.', ['https://upload.wikimedia.org/wikipedia/commons/0/09/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt800whituoft%29.pdf#page=145','https://www.folger.edu/explore/shakespeares-works/richard-ii/read/2/1/','https://anglo-norman.net/entry/fin_1']),
}
out=[]
for ref,(line,f,why,links) in cases.items():
 for cid,i,p,do,m,t in q.execute('select census_id,source_slot,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status from '+V+' where reference=?',(ref,)):
  st=json.loads(p)
  if st['source'][1:3]!=[line,0]:continue
  assert (do,m,t)==(None,None,'undecided') and not st['holds']
  base,=q.execute('select payload from stage643_v181_reconciled_census where id=?',(cid,)).fetchone()
  scope=json.loads(base)
  assert scope['reference']==ref and scope['family']=='et11:family:'+f
  keys=dict((m,h(a)) for m,a in q.execute('select id,payload from model where id like ? order by id',('stage643:model:'+f+':en:%',)))
  if f=='fin':
   assert any(k.endswith('finio') for k in keys) and not any(k.endswith('finis') for k in keys)
   old,=[o for o in scope['all_prior_source_roles'] if o['key']=='en-fine-en-verb-en:punish']
   op,=q.execute('select payload from '+old['table']+' where model=? and reference=? and reading=?',(old['model'],ref,old['key'])).fetchone()
   assert h(op)==old['sha256']
   sibling=q.execute('select exact_whole_slot_status from '+V+' where census_id=? and source_slot=?',(cid,i+1)).fetchone()
   assert sibling==('prior_exact_scope_hold',)
  else:
   assert any(k.endswith('companio') for k in keys) and not any(k.endswith(('compania','compagna','companaticum')) for k in keys)
  out.append(dict(census_id=cid,census_sha256=h(base),view_slot=i,source=st['source'],reference=ref,gloss=st['glosses'],status=t,source_urls=links,why=why,active_family_registry_receipts=keys,prior_source_roles=scope['all_prior_source_roles'],not_admission_or_classification=True))
assert len(out)==2
print(json.dumps(dict(parent_SQLite_SHA=pin,formation_only_rows=[],held_evidence_only=out),sort_keys=True,ensure_ascii=False,indent=2))
