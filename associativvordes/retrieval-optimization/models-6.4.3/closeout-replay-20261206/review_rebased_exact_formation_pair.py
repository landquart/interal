#!/usr/bin/env python3
"""Verify the independently reviewed infinitif and errante routes; output exact rows."""
import gzip,hashlib,json,sqlite3,sys
from pathlib import Path
w,d,base,out=map(Path,sys.argv[1:])
def load(p):
    with gzip.open(p,'rt') as f: return list(map(json.loads,f))
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def canon(r):return json.dumps(r,ensure_ascii=False,sort_keys=True,separators=(',',':'))
c,b=map(db,[w/'index.sqlite',base])
q={r['id']:r for r in load(w/'remaining.jsonl.gz') if not r['protected'] and r['authority'] in ('previous_admitted_archive_scope','fixed_642_intake')}
results=d/'rebase99-results'; rec=json.loads((results/'receipt.json').read_text())
assert rec['input_index_sha256']=='38462a66ec8c7a54fdff99726dfbb06cb56eea2c9737983f9401070356f1afe4'
def load_verify(name):
    p=results/name
    assert sha(p)==rec['output_hashes'][p.name]
    return {r['id']:r for r in load(p)}
don,dr=load_verify('donor-leads.jsonl.gz'),load_verify('direct-base-leads.jsonl.gz')
def I(n):return f'et11:membership:{n}'
def exact(i):
    row=b.execute('select lexeme_id,sense_id,family,language,word,status,payload from archival_diagnostic where id=?',(i,)).fetchone()
    assert row[-2]=='derivative_working_only'
    assert not c.execute('select 1 from residual where id=?',(i,)).fetchone()
    assert not c.execute('select 1 from binding where membership_id=?',(i,)).fetchone()
    assert not c.execute("select 1 from owner_model_resolution where scope=? or json_extract(payload,'$.archive_membership_id')=?",(i,i)).fetchone()
    assert not b.execute("select 1 from owner_decision d join owner_entry e on e.id=d.entry_id where e.language=? and e.word=? and d.status='excluded'",row[3:5]).fetchone()
    d=json.loads(row[-1])
    assert (d['lexeme_id'],d['sense_id'],d['family_id'],d['language'],d['word'])==row[:5]
    assert d['source_status']=='confirmed' and d['id']==i
    return d
def bound(i):
    r=c.execute('select b.model_id,m.payload from binding b join membership m on b.membership_id=m.id where m.id=?',(i,)).fetchone()
    return r[0],json.loads(r[1])
def row(n,mid,k,proof):
    i=I(n); x=exact(i); r=q[i];assert (r['word'],r['lexeme'],r['language'],r['family'])==(x['word'],x['lexeme_id'],x['language'],x['family_id'])
    p=c.execute('select language,word,F_lower,F_upper from ipm_lexeme where id=?',(r['lexeme'],)).fetchone()
    assert p[:2]==(r['language'],r['word'])
    return dict(r,scope=i,lexeme=x['lexeme_id'],sense=x['sense_id'],documented_model=mid,documented_first_component=k,
        authority='reviewed_exact_recipient_reuse_v1',first_component_proven=True,development_only=True,
        frequency_transferred=False,membership_changed=False,frequency_F=list(p[2:]),
        exact_identity_payload_sha256=hashlib.sha256(canon(x).encode()).hexdigest(),
        proof=dict(proof,exact_authorized_scope_locus=x['locator'],archive_gloss=x['gloss']))
i=I(4241); r=don[i]; m,local=bound(I(4233)); peerid,peer=bound(I(4254))
assert m==r['model']=='stage643:model:fin:fr:prefix:negative:in' and local['documented_first_component']==peer['documented_first_component']==r['component']=='in-'
assert peerid=='stage643:model:fin:es:prefix:negative:in' and peer['word']=='infinitivo' and local['word']=='infini'
for a in r['source_routes']:
    doc=a['article']; slot=doc['slots'][a['slot']]
    assert doc['word']=='infinitif' and doc['pos']=='noun' and not slot['form_of'] and exact(i)['gloss'] in slot['glosses']
    assert a['donors']==['infinitiuus'] and any(e['peer']==I(4254) and e['donor']=='infinitiuus' for e in a['witnesses'])
fr=row(4241,m,'in-',dict(publishers=['https://www.dictionnaire-academie.fr/article/A9I1181','https://www.cnrtl.fr/etymologie/infinitif',
      'https://dictionnaire-academie.fr/article/DNP1307'],reason='Académie and TLFi attest the grammatical term from late Latin infinitivus (modus). The frozen Spanish exact grammatical noun infinitivo preserves the same donor and documented derivation from infinitus. Académie separately identifies negative in- plus the past participle of finire for infinitus; this is the same earliest productive component already established in French infini. The later lexical grammatical term is not a verb inflection or a new -if model.',
      cross_language_peer=I(4254),same_language_model_witness=I(4233),same_language_witness_proof=local['source'],source_routes=r['source_routes']))
i=I(3954); r=dr[i]; parent=r['base']['base_payload']; assert parent['id']==I(3952) and parent['effective_state']=='base_classification_only' and parent['source_status']=='confirmed' and parent['gloss']=='to be wrong, to err'
assert json.loads(b.execute('select payload from archival_diagnostic where id=?',(parent['id'],)).fetchone()[0])==parent
assert len(r['edges'])==1 and r['edges'][0]['suffix']=='-ante'
for s in r['edges'][0]['source']:
    a=s['article']; slot=a['slots'][s['slot']]
    assert a['word']=='errante' and a['pos']=='adj' and not slot['form_of'] and exact(i)['gloss'] in slot['glosses']
    assert any('From errar + -ante.' in v for v in a['text'])
for s in r['edges'][0]['parent_source']:
    assert s['article']['word']=='errar' and parent['gloss'] in s['article']['slots'][s['slot']]['glosses']
template, exemplar=bound(I(8375));assert template=='stage643:model:nutr:es:native-suffix:lexical_adjective:-nte' and exemplar['documented_first_component']=='-nte'
esmid='stage643:model:err:es:native-suffix:lexical_adjective:-nte'
assert not c.execute('select 1 from model where id=?',(esmid,)).fetchone()
assert not c.execute("select 1 from membership where family='et11:family:err' and language='es' and json_extract(payload,'$.documented_first_component') in ('-nte','-ante')").fetchone()
es=row(3954,esmid,'-nte',dict(publishers=['https://dle.rae.es/errante','https://dle.rae.es/nutriente'],reason='RAE-ASALE DLE 24 gives errar + -nte, with Latin errans, -antis as the corresponding historical active participle, and separately lists the lexical adjective que yerra, matching the experimental archived adjective and the attested parent reading to be wrong, to err. The exact frozen English edition instead spells the same surface formative -ante. The published project already normalizes this lexical adjective formative to -nte (nutriente), so no separate -ante model and no automatic promotion of verbal inflection. No transposition to another language or more general sense.',
       parent_scope=I(3952),same_language_schema_precedent=I(8375),historical_participial_background='Latin errans, errantis',exact_graph_edge=r['edges'][0]))
with out.open('wb') as f,gzip.GzipFile(fileobj=f,mode='wb',mtime=0,filename='') as z:
    z.write(''.join(canon(x)+'\n' for x in sorted([fr,es],key=lambda x:x['scope'])).encode())
print(f"{out.stat().st_size} bytes, {sha(out)}")
for x in [fr,es]:print(x['scope'],x['documented_model'])
