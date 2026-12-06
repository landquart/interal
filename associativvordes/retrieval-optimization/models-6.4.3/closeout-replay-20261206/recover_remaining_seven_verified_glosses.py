#!/usr/bin/env python3
"""A-only follow-up: attach 7 archived admitted-sense glosses; do not bind models, amend membership, or score."""
import gzip, hashlib, itertools, json, sqlite3, sys
from pathlib import Path
w,o,h,source,out=map(Path,sys.argv[1:])
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
F={
 'index':(w/'index.sqlite','3a55ae3b6cd0e3e95997d4ccb0139117570b0931476677662ecd6129944ec5d4'),
 'rank':(w/'rank/model-audit.jsonl.gz','83c6b4a888d47db696fd24d2fa1d583be36c3c8c9d9a77d41421275560f89699'),
 'owner':(o,'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'),
 'predecessor_census':(h/'replay157-association-input-census.jsonl.gz','96d7ff4273d43bdbf85ec293c5f27e196f6cf7600087ecd51e3f157455e1b7cf'),
 '642_frozen_intake_transport':(source/'stage642-intake-followup-memberships.jsonl.gz','5579297c5e319a237c3ebfd13753c41c18c0397816bb3894c708b16fdc197320'),
 'de_approved_edition':(Path('interal641/kaikki/de.gz'),'e16ea346863a1d0bc9e0533f83015b3847ec8b0a065ad2620b76a19bb005b520'),
}
assert all(sha(p)==s for p,s in F.values())
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def rows(p):
    with gzip.open(p,'rt') as f:yield from map(json.loads,f)
def enc(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
c,b=map(db,(F['index'][0],o))
existing={x['model'] for x in rows(F['predecessor_census'][0])}
a=[]
for rank in rows(F['rank'][0]):
    mid=rank['model']; lex=rank['admitted_finite_winner']
    if not lex or mid in existing:continue
    q=c.execute('SELECT m.id,m.family,m.language,x.word,m.lexeme_id,m.sense_id,m.payload FROM membership m JOIN lexical_identity x ON x.id=m.lexeme_id JOIN binding b ON b.membership_id=m.id WHERE m.lexeme_id=? AND b.model_id=? AND b.typed_frequency=1',(lex,mid)).fetchall()
    assert len(q)==1
    i,f,l,wrd,x,s,p=q[0]; p=json.loads(p)
    q=c.execute('SELECT payload FROM intake_identity WHERE id=?',(i,)).fetchone()
    it=json.loads(q[0]) if q else None
    if i.startswith('stage64:confirmed-membership:'):
        dec,pay=b.execute('SELECT decision_id,payload FROM owner_confirmed_membership WHERE id=? AND family_id=? AND language=? AND word=? AND lexeme_id=? AND sense_id=?',(i,f,l,wrd,x,s)).fetchone()
        assert p['owner_decision_id']==dec and json.loads(pay)==p['original_owner_membership']
        ow=json.loads(pay)
        g=ow['source_reading']
        if isinstance(g,dict):
            assert (g['language'],g['word'])==(l,wrd)
            claim=dict(type='frozen_exact_owner_authorized_source_reading',owner_decision=dec,source_locus=g)
            gloss=g['gloss']
        else:
            assert isinstance(g,list) and g
            af,al,aw,ax,ass,j=b.execute('SELECT family,language,word,lexeme_id,sense_id,payload FROM archival_diagnostic WHERE id=?',(ow['archive_membership_id'],)).fetchone()
            assert (af,al,aw,ax,ass)==(f,l,wrd,x,s)
            ar=json.loads(j); gloss=ar['gloss']
            claim=dict(type='owner_authorized_exact_identity_join_to_archived_gloss',owner_decision=dec,
                       original_archive_scope=ow['archive_membership_id'],archive_locator=ar['locator'],
                       alternate_source_reading_anchors=g,archive_payload_sha256=hashlib.sha256(enc(ar)).hexdigest())
    elif i.startswith('et11:membership:'):
        assert it and (it['id'],it['family'],it['language'],it['word'],it['lexeme_id'],it['sense_id'])==(i,f,l,wrd,x,s)
        al,aw,ax,ass,j=b.execute('SELECT language,word,lexeme_id,sense_id,payload FROM archival_diagnostic WHERE id=?',(i,)).fetchone()
        assert (al,aw,ax,ass)==(l,wrd,x,s)
        ar=json.loads(j); g=p['proof']; gloss=ar['gloss']
        assert i==p['scope'] and p['proof']['archive_gloss']==gloss
        assert ar['locator']==g['exact_authorized_scope_locus'] and g['phase642_decision_id']==it['decision_id']
        assert [gloss] in g['sense_slots'].values()
        claim=dict(type='frozen_reinstatement_exact_sense_slot',source_edition_sha256=g['source_edition_sha256'],source_line=g['original_line'],
             exact_source_slots=g['sense_slots'],source_row_sha256=g['raw_sha256'],intake_decision=it['decision_id'])
    else:
        assert it and (it['id'],it['family'],it['language'],it['word'],it['lexeme_id'],it['sense_id'])==(i,f,l,wrd,x,s)
        g=next((x for x in rows(F['642_frozen_intake_transport'][0]) if x['id']==i),None)
        if g:
            assert set(g)-set(it)=={'gloss'} and all(g[k]==v for k,v in it.items())
            gloss=g['gloss']; claim=dict(type='frozen_intake_transport_signed_sense_record',intake_decision=it['decision_id'],source_loci=it['source_loci'])
        else:
            [(ed,pin,line,rawdigest,slot)]=it['source_loci']; assert pin==F['de_approved_edition'][1] and ed==l=='de'
            with gzip.open(F['de_approved_edition'][0],'rb') as f0:raw=next(itertools.islice(f0,line-1,None))
            assert hashlib.sha256(raw).hexdigest()==rawdigest
            j=json.loads(raw)
            assert (j['lang_code'],j['word'],j['pos'])==(l,wrd,it['pos'])
            z=j['senses'][slot]; assert not z.get('form_of') and not z.get('alt_of')
            [gloss]=z['glosses']
            claim=dict(type='frozen_raw_recipient_edition_exact_scope_slot',source_locus=it['source_loci'][0],intake_decision=it['decision_id'])
    assert isinstance(gloss,str) and gloss.strip()
    a.append(dict(model=mid,scope=i,family=f,language=l,headword=wrd,lexeme_id=x,sense_id=s,gloss=gloss,
                  reading_provenance=claim,target_sense_gate='not_reviewed',scoring_calls=0,model_binding_changed=False))
assert len(a)==7
d=dict(input_sha256={k:v[1] for k,v in F.items()},strictly_additional_exact_derivative_glosses=len(a),retained_predecessor_census_count=len(existing),
       total_documented_derivative_readings=len(existing)+len(a), new_sealed_target_packets=0,no_A_assessments_or_calls=True,rows=a)
out.write_bytes(enc(d)+b'\n')
print(sha(out),[(x['headword'],x['reading_provenance']['type']) for x in a])
