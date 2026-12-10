"""Read-only exact historical route / registry gate; no changes or admission."""
import hashlib,json,sqlite3,sys
from pathlib import Path
p=Path(sys.argv[1]).resolve(); d=Path(__file__).parent
def sha(f):
 with f.open('rb') as s:return hashlib.file_digest(s,'sha256').hexdigest()
def h(s):return hashlib.sha256(s.encode()).hexdigest()
pin='a42cf321b01821388d8e82967529b27c6582cf6cde707ebffa16d48319435ab3'  # logically pinned by the parent compiler
q=sqlite3.connect(p.as_uri()+'?mode=ro&immutable=1',uri=True)
q.execute('pragma query_only=ON')
V='stage643_v315_effective_scope_formation'
cases={
'malintention\tnoun':(1338991,'tend','Two independent original English full-sense records establish earlier lexical use: Canadian Senate 2003 Sep 24 p1893 reports Anne Cools in original English (not the adjacent translated interventions), opposing malintention to sincere mistake; Coptic Church Review original English editor on printed p140 juxtaposes noun with did not intend to diminish. Do not treat 1657 TLFi substantival malintentionné as standalone noun; original George Sand French noun is attested independently, with a dialect sense of taking against someone, so native English formation vs possible borrowed/influenced route is not discriminated. Existing intention carrier cannot be assigned from shared orthography alone.', ['https://publications.gc.ca/collections/collection_2017/sen/Y3-372-77-eng.pdf#page=13','https://uploads.strikinglycdn.com/files/d9039cc8-68cd-45ba-a396-d745e71e65b8/volume%201%20No.%203.pdf#page=49','https://upload.wikimedia.org/wikipedia/commons/2/26/Fran%C3%A7ois_le_Champi_%28IA_franoislechampi00sand%29.pdf#page=50','https://www.cnrtl.fr/etymologie/malintentionn%C3%A9']),
'Vocaloid\tnoun':(1241523,'voc','Current source discussions explicitly recognize generalized naming for competing synth engines including UTAU/Synthesizer V as a claimed tag convention, but are divided and concern a metadata tag rather than independently using the target noun qua software product. Other examples label music, synthesized singers, or even companion animation software. First-party Yamaha naming confirms proper mark and does not settle generic exact scope. Keep nonindependent earlier slots and separately held lowercase head untouched.', ['https://osu.ppy.sh/community/forums/topics/2212869?start=unread','https://forums.steinberg.net/t/vocaloid-vsti/603338','https://www.vocaloid.com/en/anniversary/history/']),
}
out=[]
for ref,(line,f,why,links) in cases.items():
 for cid,i,p,do,m,t in q.execute('select census_id,source_slot,original_slot,development_overlay,exact_whole_slot_model,exact_whole_slot_status from '+V+' where reference=?',(ref,)):
  st=json.loads(p)
  if st['source'][1:3]!=[line,2 if line==1241523 else 0]:continue
  assert (do,m,t)==(None,None,'undecided') and not st['holds']
  base,=q.execute('select payload from stage643_v181_reconciled_census where id=?',(cid,)).fetchone()
  scope=json.loads(base)
  assert scope['reference']==ref and scope['family']=='et11:family:'+f
  keys=dict((m,h(a)) for m,a in q.execute('select id,payload from model where id like ? order by id',('stage643:model:'+f+':en:%',)))
  sibling=[(x,z) for x,z in q.execute('select source_slot,exact_whole_slot_status from '+V+' where census_id=? and source_slot<>?',(cid,i))]
  if f=='voc':
   assert sibling==[(0,'nonindependent_or_gloss_missing'),(1,'nonindependent_or_gloss_missing')],sibling
   assert dict(q.execute('select exact_whole_slot_status,count(*) from '+V+' where reference=? group by exact_whole_slot_status',('vocaloid\tnoun',)))=={'prior_exact_scope_hold':4}
  out.append(dict(census_id=cid,census_sha256=h(base),view_slot=i,source=st['source'],reference=ref,gloss=st['glosses'],status=t,source_urls=links,why=why,active_family_registry_receipts=keys,prior_source_roles=scope['all_prior_source_roles'],sibling_statuses=sibling,not_admission_or_classification=True))
assert len(out)==2
print(json.dumps(dict(parent_SQLite_SHA=pin,formation_only_rows=[],held_evidence_only=out),sort_keys=True,ensure_ascii=False,indent=2))
