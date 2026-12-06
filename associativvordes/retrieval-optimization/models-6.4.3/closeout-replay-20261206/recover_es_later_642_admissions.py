"""Model only newer fixed development admissions; retain historical archive role unchanged."""
from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
spec={
12185:(90063,(0,),12186,'ad-','Exact archival physical attraction. Frozen source same complete gloss and DLE citing attrahere; earlier ad- plus trahere, same first historic lexeme branch as independent Spanish atracción.'),
12187:(478227,(0,),12188,'ex-','Exact extraction/removal of part from a whole or confined place, not mining. DLE extrahere and pin extraho; native superficial ex- plus traer would converge on same first component. Independent Spanish extracción confirms Latin historical ex-.'),
12191:(853170,(0,1),12192,'re-','Exact physically withdraw, pull back or retract, not the contractual/legal or painting homonym readings. DLE and pin Latin retrahere; earlier re- plus trahere directly attested in canonical Spanish retracción.'),
12193:(853168,(0,1),12194,'dis-','Exact distract/entertain readings. Current DLE directly cites distrahere at this head; frozen exact diverter/entertainment article gives both meanings. Latin earlier dis- plus trahere independently documented in exact Spanish distracción.'),
3371:(90258,(0,2,4),3332,'se-','Exact safe and reliable adjective. Pin and DLE Latin securus, Lewis–Short explicitly se- plus cura; earlier separating prefix, exact established English secure counterpart and separately confirmed French/Italian branches. Not insurance, sure interjection, or inflected verb.'),
3374:(29493,(0,2,3),3337,'se-','Exact safety or reliability/assurance; not state agency/protection corps. DLE Latin securitas, from securus, Latin se- plus cura, same first documented English security/French sécurité.'),
5630:(2851,(0,),5586,'ob-','Exact objection/reason against a proposition, sentence or opinion. DLE Latin obiectio; derived on obicere with ob- and iacere. This negative objection branch is witnessed by English objection and French objection, not inferred from Spanish objeto despite a shared prefix form.'),
8611:(43688,(0,),8583,'-ivus','Exact inactive/passive recipient of action adjective. DLE and pin Latin passivus. Earlier Latin pati (participial passus) underlies lexical passivus -ivus, not lexically separate passio. Excludes juridical accounts, other distinct uses and exact owner decisions.'),
8612:(889140,(0,),8584,'-ivus','Exact passive quality noun. DLE and pin Latin passivitas (from passivus), which has first lexical -ivus on pati before the latter -itas. Canonical independently reviewed English passivity confirms first branch.'),
8616:(889129,(0,),8626,'-ivus','Exact passively without action adverb. Pin pasivo plus -mente, with DLE literal definition and documented earlier Latin passivus -ivus from pati. Canonical independently reviewed Italian passivamente confirms first branch.'),
11254:(42422,(0,),11262,'con-','Exact compel contrary to will. DLE and pinned literal exact Latin constringere, con- plus stringere; Spanish retains initial s of root inside con-str-, unlike expressly rejected French contraindre/contrainte. No extension of French exclusion to a distinct fixed Spanish membership.'),
}
q=Path(sys.argv[1]);b=Batch(q)
use_strig=len(sys.argv)>3 and sys.argv[3]=='strig'
if use_strig: spec={n:r for n,r in spec.items() if n==11254}
else: spec={n:r for n,r in spec.items() if n!=11254}
raw=source(T/'es.gz',{r[0] for r in spec.values()},pin)
for n,(line,slots,parent,comp,why) in spec.items():
 i=I(n); arc=b.archive(n); x=b.p[i]
 assert arc['status']=='excluded_from_working_register' and arc['effective_state']=='role_unresolved' and arc['family_id'] is None
 dr=b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0]; d=json.loads(dr)
 assert d['production'] is False
 assert not x['protected'] and x['authority']=='fixed_642_intake' and d['id']==i and d['decision_id'].startswith('s642:decision:') and d['evidence_ids']
 assert (arc['word'],arc['lexeme_id'],arc['sense_id'],arc['language'])==(d['word'],d['lexeme_id'],d['sense_id'],d['language'])
 assert (x['word'],x['lexeme'],x['family'],x['language'])==(d['word'],d['lexeme_id'],d['family'],d['language'])
 assert not b.b.execute("select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status='excluded' and o.family_id=? and e.language=? and e.word=?",(x['family'],x['language'],x['word'])).fetchone()
 for sql in ('select 1 from residual where id=?','select 1 from owner_model_resolution where scope=?','select 1 from binding where membership_id=?','select 1 from membership where id=?'):
  assert not b.c.execute(sql,(i,)).fetchone()
 j,h,t=raw[line]; assert (j['word'],j['lang_code'],j['pos'])==(d['word'],d['language'],d['pos'])
 assert j.get('etymology_texts') or n in (5630,12193)
 readings={y:j['senses'][y] for y in slots}; assert all(y['glosses'] and not (y.get('form_of') or y.get('alt_of')) for y in readings.values())
 if n in (12185,5630,8611,8612,8616,11254): assert arc['gloss'] in readings[slots[0]]['glosses']
 old=b.c.execute('select b.model_id,m.family,m.language,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(I(parent),)).fetchone()
 witness=json.loads(old[3]); assert old[1]==x['family'] and witness['documented_first_component']==comp
 key=old[0].split(':'); assert key[:3]==['stage643','model',x['family'].split(':')[-1]]
 key[3]='es'; mid=':'.join(key)
 f=b.c.execute('select word,language,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone()
 assert f[:2]==(d['word'],'es')
 evidence=dict(exact_authorized_scope_locus=arc['locator'],archive_gloss=arc['gloss'],archive_identity_payload_sha256=H(C(arc).encode()),
  phase642_decision_id=d['decision_id'],phase642_evidence_ids=d['evidence_ids'],intake_payload_sha256=H(C(d).encode()),
  historical_witness_scope=I(parent),historical_witness_sha256=H(C(witness).encode()),
  publisher='https://dle.rae.es/'+j['word'],source_edition_sha256=pin,original_line=line,
  raw_sha256=h,trimmed_raw_sha256=t,sense_slots={k:v['glosses'] for k,v in readings.items()},
  stated_etymology=j.get('etymology_texts'),reason=why)
 b.out.append(dict(x,scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],documented_model=mid,documented_first_component=comp,
  authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
  membership_changed=False,frequency_transferred=False,frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=evidence))
b.write(sys.argv[2],len(spec))
