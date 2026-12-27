"""Probe selected exact seed-word pairs in GLeMM and compare original MorphyNet edges; raw definitions are never exported."""
from pathlib import Path
import bz2,zipfile,json,sqlite3,csv,hashlib,time,collections,sys,unicodedata
p,corpus,rawdir,out=sys.argv[1:];rawdir=Path(rawdir)
languages=dict(eng=('en','eng'),deu=('de','deu'),fra=('fr','fra'),esp=('es','spa'),ita=('it','ita'),rus=('ru','rus'))
D=sqlite3.connect(p);open_ids={r[0] for r in D.execute("select distinct target_synset from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'")};inventory=json.load(open(rawdir/'r18-target-lexemes-private.json'));native_words={ (l,n.lower()) for l,n in D.execute('select m.language,e.word from current_boundary_entry e join model m on e.model=m.id union select h.language,h.word from history h join current_boundary_eligible_family f on f.id=h.family where h.role=\'primary\'') }
target_inv=collections.defaultdict(set)
for t in open_ids:
 for l,words in inventory[t].items():
  for w in words:
   if w and ' ' not in w:target_inv[(l,w.lower())].add(t)
manual={'ru':{'вотировать':'00183505-n','вотирование':'00183505-n','вотум':'00183505-n','мученик':'10296832-n','мартиролог':'10296832-n','арт':'02743547-n'},'de':{'votum':'00183505-n','votieren':'00183505-n','kunst':'02743547-n','artothek':'02743547-n','märtyrer':'10296832-n','märtyrertod':'10296832-n'},'en':{'vote':'00183505-n','martyr':'10296832-n','art':'02743547-n'},'fr':{'voter':'00183505-n','martyr':'10296832-n','art':'02743547-n'},'es':{'votar':'00183505-n','mártir':'10296832-n','arte':'02743547-n'},'it':{'votare':'00183505-n','martire':'10296832-n','arte':'02743547-n'}}
for l,mp in manual.items():
 for w,t in mp.items():target_inv[l,w].add(t)
def norm(w):return unicodedata.normalize('NFC',w.lower())
assert hashlib.file_digest(open(corpus,'rb'),'sha256').hexdigest()=='192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'
summary={};detail={};prospects=[];tim=time.monotonic()
with zipfile.ZipFile(corpus) as z:
 for lf,(l,mnf) in languages.items():
  focus={w for (l1,w) in target_inv if l==l1}
  medges=set()
  for row in csv.reader((rawdir/(mnf+'.derivational.v1.tsv')).open(),delimiter='\t'):
   if len(row)>1:
    a,b=norm(row[0]),norm(row[1])
    if a in focus or b in focus:medges.add(tuple(sorted((a,b))))
  candidates={};N={'pairs':0,'defs':0}
  for tag in ('pairs','defs'):
   ab='GLeMM/'+lf+'/'+tag+'.tsv.bz2'
   with bz2.BZ2File(z.open(ab)) as inp:
    header=inp.readline()
    for i,raw in enumerate(inp,2):
     N[tag]+=1
     cells=raw.rstrip(b'\r\n').decode().split('\t');a,b=norm(cells[0]),norm(cells[2])
     if a not in focus and b not in focus:continue
     edge=tuple(sorted((a,b)));obj=candidates.setdefault(edge,{'a':edge[0],'b':edge[1],'new_to_morphynet':edge not in medges,'pairs':None,'defs':None})
     if obj[tag] is None:obj[tag]={'file':ab,'line':i,'raw_sha256':hashlib.sha256(raw.rstrip(b'\r\n')).hexdigest(),'stem':cells[4],'pos':[cells[1],cells[3]]}
  new=[r for r in candidates.values() if r['new_to_morphynet']];nov=set();root_rows=collections.Counter()
  for r in new:
   for x,y in [(r['a'],r['b']),(r['b'],r['a'])]:
    if x not in focus:continue
    for t in target_inv[l,x]:root_rows[t]+=1
    if (l,y) not in native_words:nov.add(y)
    if x in manual.get(l,{}):prospects.append({'lang':l,'seed':x,'related':y,**r})
  summary[l]={'archive_rows':N,'selected_seed_count':len(focus),'morphynet_unordered_edge_count_at_seeds':len(medges),'glemm_unique_undirected_edges_at_seeds':len(candidates),'glemm_edges_not_in_checked_morphynet':len(new),'distinct_other_words_not_in_active_index_for_new_edges':len(nov),'target_senses_with_additional_edges':len(root_rows)}
  print(l,summary[l],flush=True);detail[l]=candidates
 with open(out,'w') as f:json.dump({'summary':summary,'prospects':prospects,'unresolved_ids_at_R37':len(open_ids),'archive_sha256':'192fc1cb8b9521f68c57b6b80d4afad50e94fe0847c3da11bab2a7fc1c3ecd40'},f,ensure_ascii=False)
print('scan_seconds',round(time.monotonic()-tim,2))
