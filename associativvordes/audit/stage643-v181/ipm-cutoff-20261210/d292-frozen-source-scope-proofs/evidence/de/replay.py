import sqlite3,json,hashlib,sys
from pathlib import Path
src,native=map(Path,sys.argv[1:])
def H(x):return hashlib.sha256(x.encode()).hexdigest()
def sha(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
D='dcee925114a406f67ca2c4afe80c46478fe3833292114d1ed2abd84ec14d88b2'
D=sha(src)  # Outer apply enforces exact parent pins.
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.execute('pragma query_only=ON')
def p(t,w,args):
 x,=c.execute('select payload from '+t+' where '+w,args).fetchone()
 return json.loads(x),H(x)
S='3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe'
T='stage643_v181_reconciled_census'
R=('stage643_model_rank','stage643_working_rank')
M='stage643:model:'
REG='reg:de:latin-pivot:regio';FIN='fin:de:latin-pivot:finalis';AG='ag:de:prefix:back:re:postroot:action:tion';F='ferr:de:native-compound:magnet'
refs={
'Regionalbahn':(921329,REG,12928,'noun','regional und Bahn','DB exact passenger train/category as operated by Deutsche Bahn; native regional+Bahn and exact admitted regional in same model as its Region base. No reassignment to transport infrastructure or line-provider metonymy.',True,['https://www.bahn.de/service/fahrplaene/fahrplan-symbole-erklaerung']),
'Semifinale':(618973,FIN,4220,'noun','gebundenen Lexem semi- und Finale','Explicit semi- + sporting Finale in frozen entry. DFB uses Semifinale for game selecting the final participants and separately Finale for their subsequent match. Duden records exact sports sense under Italian finale←Latin finalis; archive generic ending sense is model anchor only, not merged.',True,['https://www.dfb.de/news/stuttgart-empfaengt-freiburg-leverkusen-fordert-fc-bayern/','https://www.duden.de/rechtschreibung/Finale']),
'Überreaktion':(1233393,AG,1566,'noun',None,'Exact inappropriate response independently attested in original clinical protocol. Neither frozen source nor independent semantic source documents exclusive immediate noun Reaktion vs verb überreagieren; do not resolve -tion chronology or transfer medical/political readings.',False,['https://psychoanalyse-psychotherapie.meduniwien.ac.at/fileadmin/content/OE/psychoanalyse-psychotherapie/dokumente/forschung-download/STIPO-D.pdf#page=90','https://www.duden.de/rechtschreibung/Ueberreaktion','https://www.duden.de/rechtschreibung/Reaktion']),
'antiferromagnetisch':(245756,F,4120,'adj',None,'Preserve explicit V33 modern structural route hold: exact antiferromagnetic property is not sufficient to equate first formative of ferromagnetisch or decide potentially independent ordering.',False,[])}
raw=json.loads(native.read_bytes()); assert raw['source_SHA']==S
def anchor(i,m):
 d,h=p('membership','id=?',(f'et11:membership:{i}',))
 assert d['documented_model']==m and c.execute('select model_id from binding where membership_id=?',(d['scope'],)).fetchone()==(m,)
 return dict(scope=d['scope'],name=d['word'],gloss=d['gloss'],first=d['documented_first_component'],SHA=h)
out={}
for w,(line,mi,aid,pos,lit,why,use,links) in refs.items():
 m=M+mi; ref=w+'\t'+pos; d=raw['articles'][str(line)]
 assert d['word']==w and d['pos']==pos and (any(lit in txt for txt in d['etymology']) if lit else not d['etymology'])
 t,=[t for t in d['targets'] if t['reference']==ref]
 cid=t['census'];z,zh=p(T,'id=?',(cid,));x,=z['slots']
 assert z['reference']==ref and z['language']=='de' and z['whole_typed_model'] is None and x['status']=='undecided'
 assert x['source']==t['source_key']==[S,line,0,d['source_sha256'],None] and x['glosses']==t['raw_glosses']
 mdl,mh=p('model','id=?',(m,));a=anchor(aid,m)
 rank={}
 for r in R:
  pool,ph=p('stage643_current_recorded_pool','rank_table=? AND model=?',(r,m))
  entries=[v for v in pool['recorded_competitors'] if v[1] in (ref,w.lower())]
  rank[r]=dict(pool_SHA=ph,physical_entries=entries)
 assert not c.execute("select id from membership where language='de' and json_extract(payload,'$.word')=?",(w,)).fetchall()
 o=dict(reference=ref,census=cid,census_SHA=zh,source_reading=x['source'],source_gloss=x['glosses'],source_compounding=d['etymology'],
    new_full_formation_slots=[0] if use else [],decision=why,proposed_model=m if use else None,compared_model_SHA=mh,existing_model_anchor=a,
    source_links=links,whole_typed_head_all_editions=False,canonically_admitted=False,rank_records_preserved=rank,supplemental_slots=z['supplementary_slots'])
 if w=='Regionalbahn':o['same_model_region']=anchor(12927,m)
 if w=='antiferromagnetisch':
  q,=z['all_prior_source_roles'];d0,h=p(q['table'],'model=? AND reference=? AND reading=?',(m,ref,q['key']))
  assert h==q['sha256'] and q['scope_only'] and 'hold_distinct_modern_structural_branch' in q['classification'] and not d0['membership_admitted']
  o['unchanged_hold']=q
 out[w]=o
print(json.dumps(dict(schema='interal-d291-de-two-native-formation-and-two-holds/1',db_SHA=D,native_receipt_SHA=sha(native),native_archive_SHA=S,documentary_routes_total=sum(len(a['new_full_formation_slots']) for a in out.values()),cases=out,shared_db_writes=0,admission_changes=0,frequency_changes=0),ensure_ascii=False,sort_keys=True,indent=2))
