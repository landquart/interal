"""Model only newer fixed development admissions; retain historical archive role unchanged."""
from recover import *
pin='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1'
spec={
10237:(84581,(1,),None,'-ear','Exact urban sanitation and sewerage services only. Both locked archive and source article index 1 refer to wastewater infrastructure. DLE derives current operative verb sanear from sano plus -ear, and saneamiento is action/system through sanear. Earlier denominal -ear, not -miento and not economic or guarantee readings.'),
8855:(144979,(0,),8817,'penso_iterative_verb','Exact deeply pensive adjective, including absorbed reflection. DLE explicitly cites pensatus (grammatical participle of pensare) plus -ivo; locked exact Spanish article gives pensar plus -ivo. Both converge on first lexical Latin pensare iterative of pendere before later adjective; independently confirmed exact English pensive and several Spanish descendants.'),
}
q=Path(sys.argv[1]);b=Batch(q)
raw=source(T/'es.gz',{r[0] for r in spec.values()},pin)
for n,(line,slots,parent,comp,why) in spec.items():
 i=I(n); arc=b.archive(n); x=b.p[i]
 assert arc['status']=='working_included' and arc['effective_state']=='role_unresolved' and arc['family_id']==x['family']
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
 lo,=[lo for lo in d['source_loci'] if lo[0]=='es' and lo[1]==pin and lo[2]==line and lo[3] in (h,t) and lo[4] in slots]
 if parent:
  old=b.c.execute('select b.model_id,m.family,m.language,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(I(parent),)).fetchone()
  witness=json.loads(old[3]); assert old[1]==x['family'] and witness['documented_first_component']==comp
  key=old[0].split(':'); assert key[:3]==['stage643','model',x['family'].split(':')[-1]]
  key[3]='es'; mid=':'.join(key)
 else:
  assert n==10237
  mid='stage643:model:san:es:native-suffix:denominal_verb:-ear'
  witness=None
 f=b.c.execute('select word,language,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone()
 assert f[:2]==(d['word'],'es')
 evidence=dict(exact_authorized_scope_locus=arc['locator'],archive_gloss=arc['gloss'],archive_identity_payload_sha256=H(C(arc).encode()),
  phase642_decision_id=d['decision_id'],phase642_evidence_ids=d['evidence_ids'],intake_payload_sha256=H(C(d).encode()),
  historical_witness_scope=I(parent) if parent else None,historical_witness_sha256=H(C(witness).encode()) if witness else None,exact_frozen_article_locus=lo,
  publisher='https://dle.rae.es/'+j['word'],source_edition_sha256=pin,original_line=line,
  raw_sha256=h,trimmed_raw_sha256=t,sense_slots={k:v['glosses'] for k,v in readings.items()},
  stated_etymology=j.get('etymology_texts'),reason=why)
 b.out.append(dict(x,scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],documented_model=mid,documented_first_component=comp,
  authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
  membership_changed=False,frequency_transferred=False,frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=evidence))
b.write(sys.argv[2],len(spec))
