import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1]); dest=Path(sys.argv[2])
PHYSICAL='067890256adb024011d64a7c7ab83b587bd6b7576685e185959adcd9ba1f1fde'
with src.open('rb') as f:
 assert hashlib.file_digest(f,'sha256').hexdigest()==PHYSICAL
data=[
 ('0d299932',2,126069,2,'Lane, 1616 Douce text, Furnivall ed. p.76 VI.91 uses stade for a stop in a post-horse itinerary. NED classes it as anglicized stadium. Peer etymological works disagree on the Greek root; no ST model assigned.','https://archive.org/details/johnlanescontin00austgoog/page/76/mode/2up'),
 ('0d299932',3,126069,3,'Fuller 1710 English edition p.274 uses Stade for the first stage of a disease; original Wellcome scan confirmed. NED classes it with anglicized stadium; the route from the Greek root remains disputed.','https://wellcomecollection.org/works/yncqc3km/items?canvas=294'),
 ('0d299932',4,126069,4,'ICS defines the exact re-advance substage and judges French borrowing likely, not certain; distinction between North American stade and Europe stadial prevents automatically importing NED historical route.','https://quaternary.stratigraphy.org/definitions/history-climatostratigraphy'),
 ('303aa09e',0,578819,0,'IKW compiled exact Mirakelfrucht to Synsepalum dulcificum; independent taxonomic source places it in Sapotaceae; held gloss still says Ericaceae. Already documented model applies to attested species only.','https://beauty-guide.de/wp-content/uploads/2019/03/INCI-Tabelle_IKW-Verband.pdf#page=44'),
 ('bd7fe979',1,222988,1,'Author calls reinvention a transitional state expressly in the course of radical self-transformation; this neither demonstrates settled resultant-state usage nor collapses logical distinction among process, result and state.','https://repository.uantwerpen.be/docstore/d%3Airua%3A6124#page=16'),
 ('8d8198ec',3,56514,3,'Laruelle 2022 differentiates rejection of one neoliberal script from actual implementation of neoliberal policy among illiberal regimes; this counterexample prevents treating political illiberal as invariant anti-neoliberal. Not evidence of nonexistence of a narrow use.','https://www.tandfonline.com/doi/full/10.1080/21599165.2022.2037079'),
 ('4f56723b',0,133145,0,'Cisco 1997 release defines aftermarketing company by actual aftermarket sale but does not contain a finite verb. Early CA patent has aftermarketing attributively; corresponding US text uses aftermarket modifier. No exact verb token established.','https://newsroom.cisco.com/c/r/newsroom/en/us/a/y1997/m04/sunexpress-announces-agreement-with-cisco-systems.html'),
]
def j(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
with sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
 db.execute('pragma temp_store=memory')
 assert db.execute('pragma quick_check').fetchall()==[('ok',)]
 db.executescript('''CREATE TEMP TABLE candidate(idpref text, slot int, PRIMARY KEY(idpref,slot));
 CREATE TEMP TABLE scopes AS SELECT census_id,source_slot,exact_whole_slot_status,exact_whole_slot_model FROM stage643_v390_effective_scope_formation;''')
 db.executemany('insert into candidate values (?,?)',[(p,s) for p,s,*_ in data])
 counts=dict(db.execute("SELECT json_extract(payload,'$.language'), count(*) FROM scopes s JOIN stage643_v181_reconciled_census c ON c.id=s.census_id WHERE s.exact_whole_slot_status='undecided' GROUP BY 1"))
 assert counts=={'de':7,'en':33}
 rows=[]
 for pref,slot,lex,idx,why,url in data:
  vals=db.execute("""SELECT c.id,c.payload,s.exact_whole_slot_status,s.exact_whole_slot_model FROM stage643_v181_reconciled_census c JOIN scopes s ON s.census_id=c.id AND s.source_slot=? WHERE c.id LIKE ?""",(slot,pref+'%')).fetchall()
  assert len(vals)==1
  cid,payload,state,mod=vals[0]; a=json.loads(payload); v=a['slots'][slot]
  assert v['source'][1:3]==[lex,idx] and state=='undecided' and not v['holds'] and mod is None
  rows.append(dict(census_id=cid,census_sha256=hashlib.sha256(payload.encode()).hexdigest(),slot=slot,lexeme_and_sense=[lex,idx],family=a['family'],language=a['language'],reference=a['reference'],source=v['source'],finding=why,historical_source=url,decision='bounded_no_reassignment'))
 result=dict(base='D390N',open_by_language=counts,closed_now=0,records=rows)
 dest.write_text(j(result)+'\n')
 print(hashlib.sha256(dest.read_bytes()).hexdigest(), len(rows),counts)
