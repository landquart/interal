from recover import *
q=Path(sys.argv[1]);b=Batch(q)
p={d['scope']:d for d in map(json.loads,gzip.open(q/'plan/work.jsonl.gz','rt'))}
fixed={
'456bea':(1003051,0,'cuerpo fructífero','multiword_term_model_policy_open','Exact fungal spore-bearing organ corroborated by the American Phytopathological Society bilingual glossary (which directly matches English fruiting body). Frozen entry presents a Spanish noun phrase containing inherited cuerpo and an independently formed adjective, and mentions English -ferous; it does not prove that the phrase is one word-formation model relative to corp. Canonical baseline contains no bound whitespace-bearing lexical form. Retain the exact 6.4.2 admission and term as-is, do not declare non-word or create an unvalidated type.', ['https://epp2.apsnet.org/LabExercises/Microscopio/glosario.pdf#page=14','https://www.btb.termiumplus.gc.ca/tpv2alpha/alpha-eng.html?i=1&index=esr&lang=eng&srchtxt=constituido']),
'61edb3':(18113,0,'pacense','geographic_referent_requires_source_correction','Frozen exact record says city La Paz, El Salvador; older dictionary records an erroneous reversal involving Zacatecoluca. DLE 24 and Salvadoran specialist explicitly record this demonym for department La Paz, not Zacatecoluca (viroleño/zacatecoluquense). -ense would remain invariant if provider supplies a corrigendum to that exact source referent. No overwrite of frozen sense.', ['https://dle.rae.es/pacense','https://iedra.es/palabras/pacense','https://www.elrecreodeluis.com/zonas/elsalvador/cultura.html','https://www.embajadaelsalvador.org/pages/departamentos/zona-paracentral/la-paz.php']),
'fd9f7d':(14705,3,'paceño','geographic_referent_requires_source_correction','Frozen exact record says city La Paz of department Zacatecoluca. DLE 24 and Salvadoran specialist instead attest the same demonym for department La Paz, not the city Zacatecoluca (viroleño/zacatecoluquense). -eño would remain invariant if provider supplies corrigendum to same source referent. No automatic remapping.', ['https://dle.rae.es/pace%C3%B1o','https://iedra.es/palabras/pacense','https://www.elrecreodeluis.com/zonas/elsalvador/cultura.html','https://www.embajadaelsalvador.org/pages/departamentos/zona-paracentral/la-paz.php']),
'26732d':(None,0,'panificador','exact_dictionary_requirement_open','Original archive gloss explicitly combines baker and appliance, but this precise later scope must respect the owner’s dictionary gate. Gazeta 1894 patent and manufacturers’ wording substantiate masculine appliance usage, while the masculine dictionary gloss bread maker remains ambiguous between person/thing and normative feminine panificadora is not interchangeable automatically. No model or decision change.', ['https://www.boe.es/gazeta/dias/1894/05/04/pdfs/GMD-1894-124.pdf#page=2','https://es.glosbe.com/es/en/panificador','https://dle.rae.es/panificador','https://osmarc.es/wp-content/uploads/2024/01/Catalogo-web-Lacor-2024.pdf#page=259']),
}
ed='206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1';a=source(T/'es.gz',{v[0] for v in fixed.values() if v[0]},ed);out=[]
for d in p.values():
 key=d['scope'].split(':')[-1][:6]
 if key not in fixed:continue
 lin,idx,word,status,reason,urls=fixed[key];assert word==d['word'] and d['membership_admitted_to_experiment'] and not d['protected'];loc=d['exact_article_loci'][0];assert loc[4]==idx
 i=json.loads(b.c.execute('select payload from intake_identity where id=?',(d['scope'],)).fetchone()[0]);assert loc in i['source_loci'] and i['production'] is False
 doc=dict(exact_authorized_locus=loc,exact_identity_payload_sha256=H(C(i).encode()))
 if lin:
  j,h,t=a[lin];s=j['senses'][idx];assert loc[3] in (h,t) and j['word']==word and s['glosses']
  doc.update(raw_sha256=h,trimmed_raw_sha256=t,source_line=lin,source_edition=ed,exact_gloss=s['glosses'],source_etymology=j.get('etymology_texts',j.get('etymology_text')))
 else:
  assert i['archive_scope_lineage']==I(13037);doc.update(archive_scope_lineage=I(13037),archive_gloss=b.archive(13037)['gloss'],captured_raw_verified_here=False)
 out.append({**d,'role_diagnostic':status,'proof':doc,'documentary_basis':reason,'documentary_locators':urls,'model_applied':False,'membership_changed':False,'rejected':False})
assert len(out)==4
blob=gzip.compress(''.join(C(d)+'\n' for d in sorted(out,key=lambda d:d['scope'])).encode(),mtime=0);Path(sys.argv[2]).write_bytes(blob);print(len(out),H(blob))
