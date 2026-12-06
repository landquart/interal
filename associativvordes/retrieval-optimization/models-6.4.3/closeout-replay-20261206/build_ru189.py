from recover_sharoff_ru_pos_strata import *
from automatic_frequency import dbread,canon
import gzip,collections,pymorphy3,pymorphy3_dicts_ru,json,re,hashlib
c=dbread(Path('interal643-work/replay-189/index.sqlite'))
a=[r for r in json.load(gzip.open('interal643-work/n52-prep/exact-source-threshold-worklist-189.json.gz'))['actions'] if r['language']=='ru' and 'hermit' not in r['source']]
o=Path('interal643-frequency-ru'); dp=Path(pymorphy3_dicts_ru.__file__).parent/'data'
assert json.loads((o/'ru-opencorpora-dict-lock.json').read_text())['files']=={p.name:digest(p) for p in sorted(dp.iterdir())}
m=pymorphy3.MorphAnalyzer(path=str(dp))
k=lambda w:w.casefold().replace('ё','е')
heads=collections.defaultdict(list); ws={k(r['word']) for r in a}
nat=Path('review-inputs/raw-wiktextract-data.jsonl(1)(3).gz'); h=digest(nat); assert h=='98bebfb8013064d23bc6f0981b64cd097f64e098c9e434ebb97684c9606cc2da'
rx=re.compile(br'^\{"word":\s*("(?:[^"\\]|\\.)*")')
for no,l in enumerate(gzip.open(nat,'rb'),1):
 t=rx.match(l)
 if t and k(json.loads(t[1])) not in ws:continue
 x=json.loads(l);w=x.get('word','')
 if k(w) not in ws or x.get('lang_code')!='ru': continue
 g=[(j,z['glosses']) for j,z in enumerate(x.get('senses',[])) if z.get('glosses') and not z.get('form_of') and not z.get('alt_of')]
 if g: heads[k(w)].append(dict(word=w,line=no,pos=x['pos'],etymology_count=len(x.get('etymology_texts',[])),homonym_marker=bool(x.get('etymology_number') or any('homonym' in z.get('tags',[]) for z in x['senses'])),exact_sense_slots=g,raw_line_sha256=hashlib.sha256(l).hexdigest(),source_sha256=h))
roster=[];ledger=[]; u=collections.Counter(k(w) for w, in c.execute("select word from ipm_lexeme where language='ru'"))
for key,s in SOURCES.items():
 rawp=o/(key+'.tsv.xz'); assert digest(rawp)==s['sha256']
 bags=collections.defaultdict(list)
 with lzma.open(rawp,'rt') as handle:
  for no,l in enumerate(handle,1):
   name,count,*_=l.rstrip().split('\t');w,_,tag=name.rpartition('_')
   if k(w) in ws:bags[k(w)].append([no,w,tag,int(count)])
 assert no=={'rnc':55425,'ruwac':493246}[key]
 sid='ru/'+s['approved']
 sh=json.loads(c.execute("select payload from ipm_source where id=?",(sid,)).fetchone()[0])['lock']['sha256']
 for r in {(r['lexeme'],r['source']):r for r in a if sid==r['source']}.values():
  i,w=r['lexeme'],r['word'];q=bags[k(w)]; ds=heads[k(w)]; morph=[p for p in m.parse(w) if p.is_known]; mp={(x.normal_form,x.tag.POS) for x in morph}
  bind=c.execute('select m.id,m.sense_id,m.family,m.payload,o.scope,r.protected from membership m join binding b on m.id=b.membership_id left join residual r on r.id=m.id left join owner_model_resolution o on o.scope=m.id where m.lexeme_id=? order by m.id',(i,)).fetchall()
  target=Decimal(str(r['current_ipm'][1])); st,total=reconcile_aggregate([(n,t,f) for n,v,t,f in q if v==w],target,s['denominator'],key=='ruwac')
  ev=c.execute('select ipm_lower,ipm_upper,lexical_point_ipm,state from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,sid)).fetchone()
  profile=json.loads(c.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0])
  rpos={'noun':'NOUN','verb':'INFN','adj':'ADJF'}
  pos=ds[0]['pos'] if len(ds)==1 else None
  reason=None; matches=[]
  if w=='проспект' or not bind or any(b[4] or b[5] for b in bind):reason='protected_or_no_binding'
  elif c.execute('select 1 from membership m left join residual x on x.id=m.id left join owner_model_resolution o on o.scope=m.id where m.lexeme_id=? and (x.protected=1 or o.scope is not null)',(i,)).fetchone():reason='protected_other_scope'
  elif not ev or ev[:3]!=(0,float(target),None) or profile['conflicts'] or profile['IPM'][sid]!=[0,float(target)]:reason='already_typed_or_conflicting'
  elif total is None:reason=st
  elif len(ds)!=1 or ds[0]['etymology_count']!=1 or ds[0]['homonym_marker'] or ds[0]['word']!=w or u[k(w)]!=1:reason='no_unique_recipient_head'
  elif pos not in rpos or mp!={(w,rpos[pos])}:reason='independent_lemma_or_POS_not_isolated'
  elif key=='rnc' and pos=='adj':reason='merged_RNC_adjective_adverb'
  elif len(q)!=1 or q[0][1]!=w or q[0][2]!=s['tags'][pos] or q[0][3]!=total:reason='other_original_tag_or_case'
  else:
   matches=[(u1,json.loads(p).get('gloss','')) for u1,_,_,p,*_ in bind if u1.startswith('et11:membership:') and any(json.loads(p).get('gloss','').strip() in [g.strip() for g in gs] for _,gs in ds[0]['exact_sense_slots'])]
   if not matches:reason='no_exact_archive_gloss'
  ledger.append(dict(word=w,lexeme=i,source=sid,reason=reason or 'safe_exact',q=q,d=ds,scope_gloss=[(b[0],json.loads(b[3]).get('gloss')) for b in bind],mp=sorted(mp),st=st))
  if reason:continue
  sc,g=matches[0]
  assert not profile['conflicts'] and rounded_ipm(total,s['denominator'])==target
  row=dict(lexeme=i,language='ru',word=w,source=sid,raw_sha256=s['sha256'],source_sha256=sh,IPM=[float(target)]*2,raw_lines=q,denominator=s['denominator'],dictionary=ds[0],source_original_scope=sc,archive_gloss=g,open_corpora=dict(compiler='pymorphy3==2.0.6',package='pymorphy3-dicts-ru==2.4.417150.4580142',morphology_tags=sorted(set(str(x.tag) for x in morph)),normal_form=w,POS=rpos[pos],dictionary_ledger='ru-opencorpora-dict-lock.json'),publisher=SOURCE_PAGE,scope='verified_lexeme_not_sense',sense_IPM_certified=False,archived_bindings=[dict(scope=s,sense_locator=t,family=f) for s,t,f,*_ in bind],evidence_id='stage643-sharoff-189-exact:'+i+':'+sid)
  roster.append(row)
assert len(ledger)==66
dest=Path('/tmp/stage643-freq/ru189-exact.jsonl.gz');dest.write_bytes(gzip.compress(''.join(canon(row)+'\n' for row in sorted(roster,key=lambda r:(r['lexeme'],r['source']))).encode(),mtime=0))
Path('/tmp/stage643-freq/ru189-ledger.json.gz').write_bytes(gzip.compress(canon(ledger).encode(),mtime=0))
print(len(roster),digest(dest));print(collections.Counter((r['source'].split('/')[1].split('.')[0],r['reason']) for r in ledger));print([(r['word'],r['source'],r['IPM']) for r in roster])
