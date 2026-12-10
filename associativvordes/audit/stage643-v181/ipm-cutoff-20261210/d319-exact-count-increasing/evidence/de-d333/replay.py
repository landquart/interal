import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def H(p):return hashlib.sha256(p.encode()).hexdigest()
D='37a827f4618f9114d49c1be78946ca122038e82fcfd7a121cf881118025a7b13'  # logically pinned by the parent compiler
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
ci='f39d581c670a894b9c963f93cdfa39d3d1cbdbbdd696acea4278e5fc28ff389e'
x,=c.execute('select payload from stage643_v181_reconciled_census where id=?',(ci,)).fetchone()
z=json.loads(x);a=raw['articles']['58912'];s=z['slots'][1]
assert a['word']=='Datensicherung' and s['status']=='undecided' and not s['holds']
n,=[r for r in a['targets'] if r['census']==ci and r['census_source_slot']==1]
assert s['source']==n['source_key']==[S,58912,1,a['source_sha256'],None]
assert s['glosses']==n['raw_glosses'] and 'Datenträgers' in s['glosses'][0]
ov={}
for t, in c.execute("select name from sqlite_master where name like '%formation_scope_overlay' order by name"):
 for i,y in c.execute('select source_slot,payload from '+t+' where census_id=?',(ci,)):ov[t+':'+str(i)]=H(y)
assert list(ov)==['stage643_v289_national_formation_scope_overlay:0']
print(json.dumps(dict(schema='interal-d317-de-datensicherung-medium-narrow-hold/1',parent_logical_SHA=D,native_archive_SHA=S,native_receipt_SHA=sha(native),census=ci,census_SHA=H(x),frozen_exact_scope=s,prior_scope_hashes=ov,sources=[
 {'url':'https://hub.kbv.de/spaces/itsrl/pages/63537333/Anlage%2B1%2BAnforderungen%2Bf%C3%BCr%2BPraxen','scope':'Original KBV normative annex explicitly distinguishes locking away the media of the backup from cryptographically encrypting the backup, and the recoverable contents of the copy.'},
 {'url':'https://www.mi.fu-berlin.de/w/IT/ServicesZedat','scope':'FU Berlin original workflow gives backups on separate media and separately calls physically delivered media CD-ROMs, not Datensicherung.'},
 {'url':'https://www.ks-schulverwaltung.de/download/Anleitungen/EasyGrade/EG_Hilfe_Projekt_manual.pdf#page=102','scope':'Original manual separates Datensicherung as the item saved from the Wechseldatenträger which is inserted; manufacturer examples are not an independent hardware reading merely because both nouns cooccur.'},
 {'url':'https://www.verbraucherzentrale.de/wissen/digitale-welt/apps-und-software/so-richten-sie-mit-wenigen-klicks-eine-datensicherung-ein-69763','scope':'Apparent near-hit first backup destroyed in fire also permits stored data/result lost; not an unambiguous object-denoting use.'}],
 conclusion='Preserve exact source reading, established result submeaning and earlier process overlay. All additional evidence is contrastive; it does not prove that the claimed physical-medium metonym is impossible or offer an independently documented example of it. Exact source-only hold, no whole head transfer.',new_applicable_slots=0,shared_writes=0,rank_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
