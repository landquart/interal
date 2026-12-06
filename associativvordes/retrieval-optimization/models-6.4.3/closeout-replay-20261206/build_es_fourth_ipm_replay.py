from pathlib import Path
import collections,json,sys,gzip
from decimal import Decimal
from urllib.parse import quote
from lxml import html
from automatic_frequency import canon,digest,dbread
from stage643_fr_lexical_ipm import read_tlfi,POS,PINS
O=Path(__file__).parent
R=Path(sys.argv[1]); lang=sys.argv[2]; c=dbread(R/'index.sqlite')
POOL=json.loads((O/('validated-'+lang+'.json')).read_text())
protected={i for i, in c.execute('select m.lexeme_id from residual r join membership m on m.id=r.id where r.protected=1')}
ES='es/corpes_xxi.lemma.cleaned_ipm6.json'; RAW='16203075050080abd4e5eabe35db5723bc74563707ea62244e48d94ba17d38cb'; URL='https://www.rae.es/corpes/assets/rae/files/corpes/diccionario_frecuencias_corpes_alfa.tsv'
FR={'noun':'NOUN','verb':'VERB','adj':'ADJ','adv':'ADV'}
ESP={'noun':'sustantivo','verb':'verbo','adj':'adjetivo','adv':'adverbio'}
HOLD={'citoyen','facteur','facture','respect','mercenaire','ciudadano','equivalente','salaire'}
out=[]; reject={}
for i,q in POOL.items():
 w=q['word']; lang=q['language'];pp=q['leads'][0][0]
 if w in HOLD or i in protected:reject[w]='editorial ambiguity or prior protected hold';continue
 f=O/(lang+'-'+w+'.html')
 if not f.exists():reject[w]='no primary article retrieved';continue
 if lang=='es':
  d=html.parse(str(f)); articles=d.xpath('//article[@class="o-main__article"]')
  if len(articles)!=1:reject[w]='primary content not a single article';continue
  ar=articles[0]; heads=[x.text_content().strip() for x in ar.xpath('.//h1')]
  gram=sorted({x.get('title','') for x in ar.xpath('.//abbr[@class="cat"]')})
  allowed={w}
  if pp=='adj' and w.endswith('o'):allowed.add(w+', '+w[:-1]+'a')
  if pp=='noun' and w.endswith('dor') and not any(g.startswith('adjetivo') for g in gram):allowed.add(w+', '+w+'a')
  if len(heads)!=1 or heads[0] not in allowed or not any(g.startswith(ESP[pp]) for g in gram):reject[w]='primary head or POS not exact';continue
  e={'articleCount':1,'headings':heads,'pos':gram,'articleUrl':'https://dle.rae.es/'+quote(w),'raw_sha256':digest(f)}
 else:
  e=read_tlfi(f,w,FR[pp])
  if not e:reject[w]='primary head or POS not exact';continue
 refs=[dict(scope=a,sense_locator=b,family=f,model=m,archived_reading=json.loads(z).get('gloss')) for a,b,f,m,z in c.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=? order by m.id',(i,))]
 if not refs:continue
 for s,z in sorted(q['proofs'][pp].items()):
  sid=c.execute('select sha256 from ipm_source where id=?',(s,)).fetchone()[0]
  match=c.execute('select observed_ipm from ipm_spelling where source_id=? and language=? and word=?',(s,lang,w)).fetchone()
  args={}
  if lang=='es':
   if not any(x['sense_locator']==z['sense_id'] for x in refs):reject[w]='exact historical sense not in active binding';continue
   v=Decimal(z['positive_lemma_POS_ipm']); assert match[0] and v<=Decimal(str(match[0]))
   args=dict(raw_sha256=RAW,raw_url=URL,raw_line=min(p[0] for p in z['exact_POS_loci']),raw_loci=z['exact_POS_loci'],raw_pos=z['grammatical_code'],evidence_id=f'stage643-es-corpus-POS:{RAW}:{i}')
  else:
   v=Decimal(z[3])
   if not match or match[0] is None or v!=Decimal(str(match[0])):reject[w]='POS split or rounded aggregate mismatch';continue
   rawsha,url=PINS[s];args=dict(raw_sha256=rawsha,raw_url=url,raw_line=z[0],raw_id=z[1],raw_POS=z[2],expected_POS=FR[pp],evidence_id=f'stage643-fr-exact-head:{rawsha}:{z[0]}')
  out.append(dict(language=lang,word=w,lexeme=i,source=s,source_sha256=sid,IPM=[float(v)]*2,archived_bindings=refs,dictionary_heads=q['dictionaries'],editorial_head=e,scope='verified_lexeme_not_sense',sense_IPM_certified=False,**args))
raw=b''.join((canon(r)+'\n').encode() for r in sorted(out,key=lambda a:(a['lexeme'],a['source'])))
file=O/(lang+'-exact-next.jsonl.gz');file.write_bytes(gzip.compress(raw,mtime=0))
(O/(lang+'-editorial-decisions.json')).write_text(json.dumps(dict(accepted=sorted({x['word'] for x in out}),held=reject,proof_points=len(out)),ensure_ascii=False,indent=2,sort_keys=True)+'\n')
print(lang,len(out),len({x['lexeme'] for x in out}),digest(file),sorted({x['word'] for x in out}),reject)
