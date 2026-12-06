from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
B=Batch(Path(sys.argv[1])); W={x['scope']:x for x in map(json.loads,gzip.open(Path(sys.argv[1])/'plan/work.jsonl.gz','rt'))}
N=('latin-pivot:currens','-ens:lexicalized_deverbal_adjective')
A={
3292:(50850,(0,),None,N,'Archived flowing/running adjective is inherited from Latin currens, modeled as lexicalized -ens adjective, not a pure grammatical present participle of modern correr.'),
3295:(972000,(0,),3294,('prefix:together:con','con-'),'Exact Que concurre plus pinned concurrir + -nte; prior con- proven by bound historical concurrir branch.'),
3296:(61664,(0,1),3297,('prefix:back:re','re-'),'Archived resource and appeal for help, both from Latin recursus, expressly from recurrere. Earlier re- is already confirmed for Spanish recurrir. No transfer from homographic sources.'),
3299:(66313,(0,),None,('native-suffix:deverbal_agent_or_spatial_noun:-dor','-dor'),'Archive exact corridor/hall; RAE and pinned noun identify spatial corridor, not an athlete. Native correr + -dor is documented in article.'),
3303:(456904,(0,),None,('prefix:across:trans','trans-'),'Exact passing/advancing through time. Pinned source explicitly Latin transcurrere, trans- plus currere.'),
}
I0={1010286:((0,1),('native-suffix:deverbal_action:-encia','-encia'),'Both diarrea and vergüenza are indexed as distinct regional senses by ASALE, and the locked source explicitly derives its one correncia noun from correr + -encia. Historical dictionaries also refer the diarrhea and desconcierto senses to correr; preserve distinct scope IDs.'),
994043:((0,),N,'Exact fast-flowing fluid. Pinned source derives from corriente, whose same-family currens -ens precedes -oso.'),
974342:((0,1),N,'Electrical shock and sensation analogous to it; pinned derivation corriente + -azo. The electric current lexical noun in the pinned separate corriente article is inherited from currens; do not merge slot boundaries.'),
1001860:((0,),N,'Exact torrent of water, explicitly from corriente + -ada. Earlier lexical adjective currens -ens precedes nominal senses and later regional suffix.')}
S=source(T/'es.gz',{52128,50851}|{r[0] for r in A.values()}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and j['etymology_texts']
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j['etymology_texts'],sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots); wd=B.archive(n)['word']; assert wd==pr['lemma']
 if n in (3295,3303):assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,'curr:es:'+key,comp,pr,witness=w)
base=B.archive(3291); assert base['effective_state']=='base_classification_only' and base['source_status']=='confirmed'
def intake(scope):
 z=B.c.execute('select payload from intake_identity where id=?',(scope,)).fetchone(); assert z
 d=json.loads(z[0]); assert d['production'] is False
 return d
def validate(scope,d,fam):
 x=B.p[scope]; assert not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==(fam,d['word'],d['lexeme_id'],'es')
 for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
  assert not B.c.execute(sql,(scope,)).fetchone()
 assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
 f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
 assert f[:2]==('es',d['word'])
 return x,list(f[2:])
for scope,w in W.items():
 if w['family']!='et11:family:curr' or w['language']!='es' or not scope.startswith('s642'):continue
 for lo in w['exact_article_loci']:
  if lo[1]!=pin or lo[2] not in I0:continue
  i,n=lo[2],lo[4]; slots,(key,comp),why=I0[i]
  if n not in slots:continue
  d=intake(scope); x,f=validate(scope,d,'et11:family:curr'); v=ev(i,(n,))
  assert lo in d['source_loci'] and lo[3] in (v['raw_sha256'],v['trimmed_raw_sha256']) and v['lemma']==d['word'] and v['source_pos']==d['pos']
  v.update(reason=why,exact_authorized_scope_locus=lo,base_scope=I(3291),base_payload_sha256=H(C(base).encode()),publisher={'correncia':'https://www.asale.org/damer/correncia','correntada':'https://www.asale.org/damer/correntada'}.get(d['word'],'https://dle.rae.es/'+d['word']))
  if key==N[0]:v.update(earlier_exact_native_parent=ev(50851,(2,) if i==974342 else (0,1)))
  B.out.append(dict(x,scope=scope,sense=d['sense_id'],first_component_proven=True,documented_model=P+'curr:es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=f,exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],11)
side=[]
for scope,w in W.items():
 if w['family']!='et11:family:cre' or w['language']!='es' or w['word']!='criar':continue
 d=intake(scope); x,f=validate(scope,d,'et11:family:cre')
 lo,=w['exact_article_loci']; assert lo in d['source_loci'] and lo[1].startswith('1e720953') and lo[3].startswith('e2a5bb92')
 v=ev(52128,(lo[4],))
 side.append(dict(scope=scope,sense=d['sense_id'],lexeme=d['lexeme_id'],family=x['family'],exact_authorized_scope_locus=lo,
  native_corresponding_sense_article=v,publisher='https://dle.rae.es/criar',documentary_role='inherited_base_no_lexical_first_formative',
  preserves_membership=True,model_assignment=None,model_competitor_effect='none if methodological base-role gate is confirmed; not acted here',
  reason='RAE and independently pinned Spanish source link criar directly to Latin creāre, with phonological change but no formative. Distinct meanings are retained; -ar is conjugation, not an independently proven lexical derivation. No automatic exclusion or scope mutation.',
  exact_identity_payload_sha256=H(C(d).encode())))
assert len(side)==11
blob=gzip.compress(''.join(C(x)+'\n' for x in sorted(side,key=lambda y:y['scope'])).encode(),mtime=0)
Path(sys.argv[3]).write_bytes(blob); print(len(side),H(blob))
