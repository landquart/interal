import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
C=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
H=lambda x:hashlib.sha256(x).hexdigest()
F=lambda p: hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
DB=lambda p:sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
I=lambda n:'et11:membership:'+str(n)
P='stage643:model:'
E={
13639:('continente','ten',(0,1),11798,'ten:es:prefix:together:con','con-','RAE 1b/2, from contener / continens / contineo; containing and landmass readings.'),
13640:('continente','ten',(0,),11798,'ten:es:prefix:together:con','con-','Exact containing adjective from contener / contineo, not separate abstinence scope.'),
57742:('teniente','ten',(0,1),11795,'ten:es:native-suffix:deverbal_lexical_noun:-iente','-iente','Loan-free tener + -iente, same -nte participial formative which is lexicalized in the two occupations.'),
152643:('gracejo','grat',(0,1,2),5215,'grat:es:latin-pivot:gratia','-ia','Pinned noun names gracia and -ejo; first inherited from gratia, -ia.'),
40901:('fondear','fund',(0,),4624,'fund:es:native-suffix:denominal_verb:-ear','-ear','RAE fondear comes from fondo; exact vessel-anchoring reading, not sleep.'),
40902:('fondear','fund',tuple(range(6)),4624,'fund:es:native-suffix:denominal_verb:-ear','-ear','Pinned fondo + -ear explicitly covers exact maritime/probing readings attested DLE 1, 2a, 2b, 3 and 4.'),
853410:('agenciar','ag',(0,1),1614,'ag:es:latin-pivot:agens','agens:lexicalized_agent','agencia + -ar, agencia from medieval agentia, in turn from agens (RAE).'),
882355:('agenciero','ag',(0,),1614,'ag:es:latin-pivot:agens','agens:lexicalized_agent','agencia + -ero adjective, earlier agentia / agens (RAE agencia).'),
882356:('agenciero','ag',(0,1),1614,'ag:es:latin-pivot:agens','agens:lexicalized_agent','agencia + -ero occupational noun, earlier agentia / agens (RAE agencia).'),
48333:('agencia','ag',tuple(range(5)),1614,'ag:es:latin-pivot:agens','agens:lexicalized_agent','Archived agency/office/activity. RAE 1a–1e and pinned native slots 0–4 authoritatively join agentia ← agens.'),
}
T=[
(1377,56350,1376,'fac:it:latin-pivot:verifico','veri-:lexical_compound','verifica via verificare, explicitly verus + facere'),
(12458,56350,12457,'ver:it:latin-pivot:verifico','verificare_compound_on_verus','verifica via verificare, explicitly verus + facere'),
(1378,468170,1376,'fac:it:latin-pivot:verifico','veri-:lexical_compound','verificabile formed from verificare, previously proved same-language compound'),
(12460,468170,12457,'ver:it:latin-pivot:verifico','verificare_compound_on_verus','verificabile formed from verificare, previously proved same-language compound'),
(1361,134217,1360,'fac:it:latin-pivot:certifico','certi-:lexical_compound','certificato via French certificat and Medieval Latin certificatum from certificare'),
(2572,134217,2571,'cert:it:latin-pivot:certifico','-fic-:lexical_compound','certificato via French certificat and Medieval Latin certificatum from certificare'),
(1362,49042,1360,'fac:it:latin-pivot:certifico','certi-:lexical_compound','certificazione formed from certificare, certus + facere'),
(2573,49042,2571,'cert:it:latin-pivot:certifico','-fic-:lexical_compound','certificazione formed from certificare, certus + facere'),
(1358,422126,1266,'fac:it:latin-pivot:rectifico','recti-:lexical_compound','rettificare from Late Latin rectificare: rectus + facere'),
(9997,422126,9968,'reg:it:latin-pivot:rectifico','-fic-:lexical_compound','rettificare from Late Latin rectificare: rectus + facere'),
(1359,335801,1266,'fac:it:latin-pivot:rectifico','recti-:lexical_compound','rettifica derived from rettificare, captured at 422126, where rectus + facere are specified'),
(1066,51496,1075,'ven:it:prefix:between:inter','inter-','Latin interventus is the action noun of intervenire, whose exact Italian witness documents earlier inter-'),
(440,51496,435,'inter:it:latin-pivot:intervenio','venire:lexical_compound','Latin interventus is the action noun of intervenire, whose exact Italian witness documents earlier inter + venire'),
(2531,605684,2495,'ced:it:prefix:between:inter','inter-','intercedere from Latin intercedere, explicitly inter- + cedere in the exact source'),
(444,605684,399,'inter:it:latin-pivot:intercedo','cedere:lexical_compound','intercedere from Latin intercedere, explicitly inter- + cedere in the exact source'),
]
PIN={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','it':'075c981ca609a66d62471b9484b612b3269843aa6790806acd4bbb7615811d80'}
def load(lang,lines,dir):
 p=dir/(lang+'.gz'); assert F(p)==PIN[lang],lang
 out={}
 for i,x in enumerate(gzip.open(p,'rb'),1):
  if i in lines:out[i]=(json.loads(x),H(x),H(x.rstrip(b'\r\n')))
  if i==max(lines):break
 assert len(out)==len(lines)
 return out
def run():
 d=Path(__file__).parent
 c,b=map(DB,sys.argv[1:3])
 pending={x['id']:x for x in map(json.loads,gzip.open(sys.argv[3],'rt'))}
 es=load('es',set(E),d); it=load('it',{x[1] for x in T},d)
 def archive(id):
  r=b.execute('select payload from archival_diagnostic where id=?',(id,)).fetchone()
  assert r,id
  return json.loads(r[0])
 def proof(lang,n,a,s,reason):
  j,h,k=a; assert j.get('etymology_texts'),(lang,n)
  return dict(source_edition_sha256=PIN[lang],original_line=n,raw_sha256=h,trimmed_raw_sha256=k,source_pos=j['pos'],slot=s,source_gloss=j['senses'][s]['glosses'] if s is not None else None,stated_etymology=j['etymology_texts'],reason=reason)
 def emit(id,data,key,comp,w,proof):
  x=next((v for v in pending.values() if v['id']==id),None); assert x and not x.get('protected'),id
  family,lang=key.split(':')[:2]
  lex,sense,word=data['lexeme_id'],data['sense_id'],data['word']
  assert (x['family'],x['word'],x['lexeme'],x['language'])==('et11:family:'+family,word,lex,lang),id
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not c.execute(sql,(id,)).fetchone(),id
  assert not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],lang,word)).fetchone(),id
  z=c.execute("select m.payload from membership m join binding z on m.id=z.membership_id where m.id=?",(I(w),)).fetchone()
  if z:
   witness=json.loads(z[0]); assert witness['documented_first_component']==comp,(id,w,comp)
  else:
   witness=archive(I(w)); assert witness['source_status']=='confirmed' and witness['effective_state']=='base_classification_only',(id,w)
  proof.update(witness_scope=I(w),witness_payload_sha256=H(C(witness).encode()))
  ft=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(lex,)).fetchone(); assert ft and ft[:2]==(lang,word),id
  return dict(x,scope=id,lexeme=lex,sense=sense,documented_model=P+key,documented_first_component=comp,authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,frequency_transferred=False,membership_changed=False,frequency_F=list(ft[2:]),exact_identity_payload_sha256=H(C(data).encode()),proof=proof)
 results={'es':[],'it':[]}
 for id,x in sorted(pending.items()):
  if not id.startswith('s642:') or x['language']!='es' or x['word'] not in {v[0] for v in E.values()}:continue
  t=json.loads(c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert not t['production']
  for n,(word,fam,slots,w,key,comp,reason) in E.items():
   j,h,k=es[n]
   if word!=x['word'] or j['pos']!=t['pos'] or x['family']!='et11:family:'+fam:continue
   loc=[u for u in t['source_loci'] if u[0]=='es' and u[4] in slots and ((u[1],u[2],u[3])==(PIN['es'],n,h) or u[3] in (h,k))]
   if not loc:continue
   assert len(loc)==1 and j['word']==word
   z=j['senses'][loc[0][4]]; assert not (z.get('form_of') or z.get('alt_of'))
   p=proof('es',n,es[n],loc[0][4],reason); p.update(exact_authorized_scope_locus=loc[0],publisher='https://dle.rae.es/'+word)
   if n in (853410,882355,882356):p.update(intermediate_source=proof('es',48333,es[48333],None,'Same branch in medieval agentia'))
   results['es'].append(emit(id,t,key,comp,w,p))
 for id0,w,key,comp,word,gloss,n in [(1615,1614,E[48333][4],E[48333][5],'agencia','агентство, деятельность',48333),(4978,4965,'grad:es:latin-pivot:graduare','-uare','graduar','1.a. tr. Dar a algo el grado o calidad que le corresponde.Graduar la salida del agua',None)]:
  id=I(id0); t=archive(id); assert t['gloss']==gloss and t['word']==word and t['source_status']=='confirmed'
  p=proof('es',n,es[n],None,E[n][-1]) if n else {'reason':'RAE 1a reproduces exact gloss and water-outlet illustration; RAE etymology medieval graduare from gradus, model notation -uare independently recorded in FR.'}
  p.update(exact_authorized_scope_locus=t['locator'],publisher='https://dle.rae.es/'+word,publisher_sense='1a–1e' if n else '1a')
  results['es'].append(emit(id,t,key,comp,w,p))
 for n,line,w,key,comp,why in T:
  id=I(n); t=archive(id); a=it[line]; j=a[0]; assert t['word']==j['word'] and t['gloss'] in j['senses'][0]['glosses'] and t['source_status']=='confirmed'
  p=proof('it',line,a,0,why); p.update(exact_authorized_scope_locus=t['locator'],publisher='https://www.treccani.it/vocabolario/'+t['word']+'/')
  if line==335801:p.update(intermediate_source=proof('it',422126,it[422126],0,'Explicit first compound from rectificare Latin.'))
  results['it'].append(emit(id,t,key,comp,w,p))
 for lang,rows in results.items():
  expected=22 if lang=='es' else 15
  assert len({r['scope'] for r in rows})==len(rows)==expected,(lang,len(rows))
  blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(rows,key=lambda y:y['scope'])).encode(),mtime=0)
  o=Path(sys.argv[4])/(lang+'-restored.jsonl.gz'); o.parent.mkdir(exist_ok=True,parents=True); o.write_bytes(blob)
  print(lang,len(rows),H(blob))
if __name__=='__main__':run()
