"""Model only the exact newer 6.4.2 admission; older archive role remains unchanged."""
from recover import *
pin='33c7b73bc11d2533c9c0e0be6484ded76bd9ff29337065f2070b4f1b7d2e4f3c'
spec={
 10845:(287417,(0,),10846,'dis-','Exact separate/decompose sense; TLFi confirms Latin dissolvere dis- plus solvere, later spelling analogy with absoudre does not change the first formative.'),
 10847:(265074,(3,5),10848,'re-','Exact solve or resolve a question, including come to a decision; TLFi identifies Latin resolvere, earlier re-, not a modern independent noun model.'),
 10849:(258104,(0,),10850,'ab-','Exact legal discharge from an accusation, not ecclesiastical or polite forgiveness; Latin absolvere ab- plus solvere, the same earlier ab- proven in absolu and absolution.'),
 12170:(290793,(0,),12171,'ex-','Exact extract from a body or place. TLFi traces extrahere and Vulgar Latin extragere, the first ex- identical in both branches.'),
 12176:(287566,(0,),12177,'dis-','Exact divert from an occupation, not the later casual entertainment only. Frozen recipient and TLFi trace Latin distrahere, first dis- relative to trahere.'),
}
q,src,output=map(Path,sys.argv[1:]); b=Batch(q)
raw=source(src,{r[0] for r in spec.values()},pin)
for n,(line,slots,parent,comp,why) in spec.items():
    i=I(n); arc=b.archive(n); x=b.p[i]
    assert arc['status']=='excluded_from_working_register' and arc['effective_state']=='role_unresolved' and arc['family_id'] is None
    d=json.loads(b.c.execute('select payload from intake_identity where id=?',(i,)).fetchone()[0]); assert d['production'] is False
    assert not x['protected'] and x['authority']=='fixed_642_intake' and d['id']==i and d['decision_id'].startswith('s642:decision:') and d['evidence_ids']
    assert (arc['word'],arc['lexeme_id'],arc['sense_id'],arc['language'])==(d['word'],d['lexeme_id'],d['sense_id'],d['language'])
    assert (x['word'],x['lexeme'],x['family'],x['language'])==(d['word'],d['lexeme_id'],d['family'],d['language'])
    assert not b.b.execute("select 1 from owner_decision o join owner_entry e on o.entry_id=e.id where o.status='excluded' and o.family_id=? and e.language=? and e.word=?",(x['family'],x['language'],x['word'])).fetchone()
    for sql in ('select 1 from residual where id=?','select 1 from owner_model_resolution where scope=?','select 1 from binding where membership_id=?'):
        assert not b.c.execute(sql,(i,)).fetchone()
    j,h,t=raw[line]; assert (j['word'],j['lang_code'],j['pos'])==(d['word'],d['language'],d['pos']) and j['etymology_texts']
    readings={y:j['senses'][y] for y in slots}; assert all(y['glosses'] and not (y.get('form_of') or y.get('alt_of')) for y in readings.values())
    if n!=10847:assert arc['gloss'] in readings[slots[0]]['glosses']
    old=b.c.execute('select b.model_id,m.family,m.language,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(I(parent),)).fetchone()
    witness=json.loads(old[3]); assert old[1:3]==(x['family'],'fr') and witness['documented_first_component']==comp
    f=b.c.execute('select word,language,F_lower,F_upper from ipm_lexeme where id=?',(d['lexeme_id'],)).fetchone()
    assert f[:2]==(d['word'],'fr')
    evidence=dict(exact_authorized_scope_locus=arc['locator'],archive_gloss=arc['gloss'],
       phase642_decision_id=d['decision_id'],phase642_evidence_ids=d['evidence_ids'],
       historicative_witness_scope=I(parent),historical_witness_sha256=H(C(witness).encode()),
       publisher='https://www.cnrtl.fr/etymologie/'+j['word'],source_edition_sha256=pin,original_line=line,
       raw_sha256=h,trimmed_raw_sha256=t,sense_slots={k:v['glosses'] for k,v in readings.items()},
       stated_etymology=j['etymology_texts'],reason=why)
    b.out.append(dict(x,scope=i,lexeme=d['lexeme_id'],sense=d['sense_id'],documented_model=old[0],documented_first_component=comp,
      authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
      membership_changed=False,frequency_transferred=False,frequency_F=list(f[2:]),exact_identity_payload_sha256=H(C(d).encode()),proof=evidence))
b.write(output,len(spec))
