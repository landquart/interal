from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
q=Path(sys.argv[1]); B=Batch(q)
p={x['scope']:x for x in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}








A={}
I0={
1003317:('cur',(0,),('native-suffix:denominal_collective:-ío','-ío'),'Exact set of characteristic acts and sayings of priests. Pin explicitly cura plus -ío; DLE confirms priest sense under Latin cura, care. That occupational sense is semantic specialization, not independently documented lexical morphology before the native collective -ío.'),
95343:('fac',(0,),('latin-pivot:facilis','-ilis:deverbal_ability_adjective'),'Exact diminutive adjective of easy. Not finite verb facilito from facilitar in separate article. Pin fácil plus -ito and DLE exact base from Latin facilis, whose earlier lexical -ilis already canonical before the Spanish diminutive.'),
145106:('fac',(0,),('latin-pivot:satisfacio','satis-:lexical_compound'),'Exact adjectival satisfies; not separately published technical product noun. Pin satisfacer plus -tor, historic Barcia specifies same Latin family derived in satisfactio, through Latin satisfacere from satis and facere as established in canonical exact satisfacer.'),
37679:('manu',(0,),('native-suffix:denominal_diminutive:-ito','-ito'),'Exact affectionate little hand; pin mano plus -ito. Catalogue alternative Mexican sibling/friend term derives from hermanito, separate historical purgative manito from maná, and those are not this model. Lexically diminutive rather than inflected grammar.'),
71351:('don',(0,),('latin-pivot:donatio','-atio'),'Exact official owner family don, not archive da. Frozen native recipient donation act and DLE directly attest Latin donatio. Lewis–Short derivation from donare and owner-reviewed cognate French donation corroborate earliest -atio relative to family don where lexical donare is the root base. No truth, model, representative, or frequency copied from the original da family.'),
}
URL={1003317:'https://dle.rae.es/cura',95343:'https://dle.rae.es/fácil',145106:'https://lalengua.es/palabra/satisfactor',37679:'https://dle.rae.es/mano',71351:'https://dle.rae.es/donación'}
owner_don_id='stage64:confirmed-membership:31914beada44cf1896708c6d8f6603a0bae3447ed2f11c8c853a278df1194911'
donraw=B.c.execute("select m.payload,b.model_id,m.family from membership m join binding b on m.id=b.membership_id where m.id=?",(owner_don_id,)).fetchone()
assert donraw[1:]==('stage643:model:don:fr:latin-pivot:donatio','stage64:owner-family:don')
owner_don=json.loads(donraw[0]); assert owner_don['documented_first_component']=='-atio'
S=source(T/'es.gz',{z[1] for z in A.values() if z[1]}|set(I0),pin)
def ev(i,slots):
 j,h,k=S[i]; assert j['lang_code']=='es' and (j.get('etymology_texts'))
 ss={n:j['senses'][n] for n in slots}
 assert all(not(x.get('form_of') or x.get('alt_of')) and x['glosses'] for x in ss.values())
 return dict(source_edition_sha256=pin,original_line=i,raw_sha256=h,trimmed_raw_sha256=k,lemma=j['word'],source_pos=j['pos'],stated_etymology=j.get('etymology_texts'),sense_slots={n:x['glosses'] for n,x in ss.items()})
for n,(fam,i,slots,w,(key,comp),reason) in A.items():
 pr=ev(i,slots) if i else {}; wd=B.archive(n)['word']; assert not i or wd==pr['lemma']
 if False:assert any(B.archive(n)['gloss'] in s for s in pr['sense_slots'].values())
 pr.update(reason=reason,publisher='https://dle.rae.es/'+wd)
 B.use(n,fam+':es:'+key,comp,pr,witness=w)
base={k:B.archive(n) for k,n in {'cur':3366,'fac':1298,'manu':80}.items()}
assert all(b['source_status']=='confirmed' for b in base.values())
reverse={h:i for i,v in S.items() for h in v[1:3]}
for id,w in p.items():
 if w['language']!='es' or not id.startswith('s642') or w['family'].split(':')[-1] not in (set(base)|{'don'}):continue
 for lo in w['exact_article_loci']:
  i=reverse.get(lo[3],lo[2] if lo[1]==pin else None)
  if i not in I0:continue
  fam,slots,(key,comp),why=I0[i]
  n=lo[4]
  if n not in slots:continue
  v=ev(i,(n,)); assert lo[3] in (v['raw_sha256'],v['trimmed_raw_sha256'])
  d=json.loads(B.c.execute('select payload from intake_identity where id=?',(id,)).fetchone()[0]); assert d['production'] is False
  x=B.p[id]; assert not x['protected'] and (x['family'],x['word'],x['lexeme'],x['language'])==(('stage64:owner-family:' if fam=='don' else 'et11:family:')+fam,d['word'],d['lexeme_id'],'es')
  assert lo in d['source_loci'] and v['lemma']==d['word'] and v['source_pos']==d['pos']
  for sql in ('select 1 from residual where id=?','select 1 from binding where membership_id=?','select 1 from owner_model_resolution where scope=?'):
   assert not B.c.execute(sql,(id,)).fetchone()
  assert not B.b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where d.family_id=? and e.language=? and e.word=? and d.status='excluded'",(x['family'],'es',x['word'])).fetchone()
  f=B.c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(x['lexeme'],)).fetchone()
  assert f[:2]==('es',d['word'])
  v.update(reason=why,exact_authorized_scope_locus=lo,historical_model_witness_scope=base[fam]['id'] if fam in base else owner_don_id,historical_model_witness_payload_sha256=H(C(base[fam] if fam in base else owner_don).encode()),publisher=URL[i])
  if fam=='don':
   assert d['archive_scope_lineage']=={'no_automatic_transfer':True,'prior_family':'et11:family:da','prior_membership_id':I(3436)}
   assert d['decision_id'].startswith('s642:decision:') and d['evidence_ids'] and owner_don['original_owner_membership']['authority']=='owner_explicit'
   v.update(phase642_decision_id=d['decision_id'],phase642_evidence_ids=d['evidence_ids'],not_transferred_from_da=True)
  B.out.append(dict(x,scope=id,sense=d['sense_id'],first_component_proven=True,documented_model=P+fam+':es:'+key,documented_first_component=comp,
   authority='reviewed_exact_recipient_reuse_v1',development_only=True,frequency_transferred=False,membership_changed=False,
   frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=v))
B.write(sys.argv[2],len(B.out))
