import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='4fe81cfaa403cadff3466cbbab9550bc24ef9d68a008a67cf40f1ddb1e096347'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
C='curr:de:latin-pivot:cursus'; ST='st:de:latin-pivot:statio'; NA='nasc:de:latin-pivot:natio'; VE='vert:de:latin-pivot:versio'
refs={
'Messstation':(402844,ST,'et11:membership:11157','Mess- (von Messung) und dem Substantiv Station','Native measuring facility; Duden separately defines scientific Station and identifies the statio donor. Transport-stop archive anchor establishes same formation model, not semantic identity with a measuring facility.',['https://www.duden.de/rechtschreibung/Station','https://luftdaten.umweltbundesamt.de/air-data/sn/stations']),
'Höchstkurs':(423000,C,'et11:membership:3268','Adjektivs hoch und dem Substantiv Kurs','Exact highest traded quotation within relevant period, not course, direction or instruction. Existing Kursverlust independent exact stock-market use pins same accepted model.',['https://live.deutsche-boerse.com/wissen/lexikon/kurs','https://www.boersennews.de/lexikon/begriff/hoechstkurs/545/']),
'Mikronation':(423152,NA,'et11:membership:7924','Mikro- und dem Substantiv Nation','Mikro- + Nation for a self-styled state not legally a state, not small legally recognized sovereign state; no asserted exact historic coining date or parallel borrowing exclusion.',['https://utheses.univie.ac.at/thesis/10077#page=111']),
'Versionsgeschichte':(701126,VE,'et11:membership:12489','Version und Geschichte sowie dem Fugenelement -s','Version + linking s + Geschichte: exact webpage displaying successive revisions of corresponding article. Not all software change histories.',['https://www.mediawiki.org/wiki/Help%3AHistory/de','https://www.duden.de/rechtschreibung/Version']),
'Intensivstation':(107588,ST,'et11:membership:11157','Adjektiv intensiv und dem Substantiv Station','Same exact native physical line, sense index, definition and morphology already present as accepted experimental TEND intensivus; keep current TEND route, no duplicate ST registration.',['https://www.duden.de/rechtschreibung/Station'])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
DUP='s642:membership:ad9e3a563659dbfbbbbae29f6cc452d720f782e95672ff9df0e9ad300ba1db78'
KURS='s642:membership:57d600038b2b06156cb0700ba7c01d4434f1af118b091d3cf7d52eef35120fb9'
def anchor(scope,model):
 a,ah=p('membership','id=?',(scope,))
 assert a['documented_model']==model and c.execute('select model_id from binding where membership_id=?',(scope,)).fetchone()==(model,)
 return a,{'scope':scope,'sense':a['sense'],'name':a['word'],'gloss':a['gloss'],'first':a['documented_first_component'],'SHA':ah}
out={}
for w,(line,mi,aid,lit,why,links) in refs.items():
 m=M+mi; ref=w+'\tnoun'; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']=='noun' and any(lit in txt for txt in d['etymology'])
 t,=[t for t in d['targets'] if t['reference']==ref]
 cid=t['census'];z,zh=p(T,'id=?',(cid,));x,=z['slots']
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and x['status']=='undecided'
 assert x['source']==t['source_key']==[S,line,0,d['source_sha256'],None] and x['glosses']==t['raw_glosses']
 mdl,mh=p('model','id=?',(m,));_,a=anchor(aid,m)
 ranks={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  ranks[r]=dict(pool_SHA=ph,physical_entries=entries)
 o=dict(reference=ref,census=cid,census_SHA=zh,source_reading=x['source'],source_gloss=x['glosses'],
    source_compounding=d['etymology'],new_full_formation_slots=[] if w=='Intensivstation' else [0],decision=why,
    proposed_model=None if w=='Intensivstation' else m,compared_model_SHA=mh,existing_model_anchor=a,source_links=links,whole_typed_head_all_editions=False,canonically_admitted=False,
    rank_records_preserved=ranks,untouched_supplemental_slots=z['supplementary_slots'])
 if w=='Intensivstation':
  a0,dd=anchor(DUP,M+'tend:de:latin-pivot:intensivus')
  k=a0['source']['published_binding']; _,s,l,h,slot=k['source_locus']
  assert (s,l,slot,k['source_reading'],k['source_formation'])==(S,line,0,x['glosses'][0],d['etymology'])
  assert h!=d['source_sha256']
  o.update(same_physical_scope_already_admitted_other_route=dd,different_scope_serialization_hash=h,do_not_duplicate=True)
 else:
  assert not z['supplementary_slots'] and not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 if w=='Höchstkurs':
  a0,dd=anchor(KURS,m); assert 'Börsenkurs' in a0['source']['published_binding']['source_reading'];o['financial_parallel']=dd
 out[w]=o
print(json.dumps(dict(schema='interal-d290-de-four-native-formation-and-one-duplicate/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(a['new_full_formation_slots']) for a in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
