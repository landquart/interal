from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';q=Path(sys.argv[1]); b=Batch(q)
p=list(map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt')))
src={2033:('stage64:owner-family:don','donar',(0,),'DLE donar directly Latin donare. Frozen owner-reviewed French donation model explicitly uses donare as first base under don and the first lexical -atio after it. This exact Spanish donor root verb is base-only in that specific owner-defined family; no transfer from da.'),
55041:('et11:family:fac','facer',(0,),'DLE facer directly Latin facere. The archaic national variant is the base verb, not a historically distinct lexical formation.'),
77657:('et11:family:loc','locus',(0,),'Exact scientific place on chromosome sense, DLE locus directly Latin locus. The scientific semantic specialization alone does not establish a first lexical formative.'),
18320:('et11:family:sal','sales',(0,1,2),'Exact lexical uses of salts in mixtures, inhalant substance, or bath preparations. Pinned etymology sal with flexive plural -es (not independent lexeme formation); specialized literal senses are retained and not automatically indexed as morphological models.')}
z=source(T/'es.gz',set(src),pin)
by={h:i for i,(j,r,k) in z.items() for h in (r,k)}
out=[]
for x in p:
 if x['language']!='es' or not x['scope'].startswith('s642:'):continue
 id=x['scope']
 if x['protected'] or id not in b.p:continue
 for lo in x['exact_article_loci']:
  i=by.get(lo[3])
  if i is None:continue
  fam,word,senses,why=src[i]
  if x['family']!=fam or x['word']!=word or lo[4] not in senses:continue
  j,h,k=z[i];y=j['senses'][lo[4]];d=json.loads(b.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  assert lo in d['source_loci'] and lo[3] in (h,k) and j['word']==d['word'] and j['pos']==d['pos']
  assert y['glosses'] and not (y.get('form_of') or y.get('alt_of'))
  if word=='donar':
   assert d['archive_scope_lineage']=={'no_automatic_transfer':True,'prior_family':'et11:family:da','prior_membership_id':I(3443)}
  out.append(dict(scope=id,lexeme=d['lexeme_id'],sense=d['sense_id'],exact_locus=lo,family=d['family'],source_edition_sha256=pin,source_line=i,
   raw_sha256=h,trimmed_sha256=k,publisher='https://dle.rae.es/'+('sal' if word=='sales' else word),native_gloss=y['glosses'],stated_etymology=why,
   diagnostic_role='inherited_base_no_lexical_first_formative' if word!='sales' else 'lexical_reading_on_grammatical_plural_no_lexical_first_formative',
   preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate confirmed; not acted here'))
assert len({x['scope'] for x in out})==len(out)==6
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(out,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[2]).write_bytes(blob);print(len(out),H(blob))
