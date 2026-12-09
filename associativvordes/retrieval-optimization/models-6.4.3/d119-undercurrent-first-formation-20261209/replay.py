#!/usr/bin/env python3
"""Replay the source-only CURR decision and preserve separate form-gate reviews."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','prior','wikitext','scan','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
vpath=a.checkpoint/'validator.py'
inputs={'validator':sha(vpath),'prior':sha(a.prior),'wikitext':sha(a.wikitext),'printed_scan':sha(a.scan)}
assert inputs=={'validator':'22ac1db9c2ebf141066733c312ef7a8b9d86ce262790329bc5f3fc6cf9db7384','prior':'ceaed1eee0a6f0e7a327a5ea0903b08488c5edfad6da6b5b9dc2b175be55ea0a','wikitext':'03655576ee0f95cdbd23039128bc106a732aa14a27a50497efc3bb48ab6d405d','printed_scan':'e60b9f0b6e6d757972b8a15b1960d92c6cc5927b60dbf55e20115f9ddd7dbb04'}
sp=importlib.util.spec_from_file_location('v181_validator',vpath)
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
q=a.checkpoint/'remaining.jsonl.gz'; d1=a.checkpoint/'d1.gz'; d2=a.checkpoint/'d2.jsonl'
prior=v.load(a.prior);allq=v.load(q); known={v.indexkey(x) for x in v.load(d1)+[r for r in v.load(d2) if r['research_status']=='documented_model_reference']+prior}
def scope(i,m,f):
    row,=[r for r in allq if r['family']==f and r['slot']['source'][1:3]==[i,m]]
    assert row['slot']['status']=='undecided' and not row['slot']['holds'] and v.indexkey(row) not in known
    return row
u=scope(81514,0,'et11:family:curr')
assert u['slot']['glosses']==['To flow under some surface.'] and u['reference']=='undercurrent\tverb'
raw=a.wikitext.read_text()
wt=raw.split('===Verb===',1)[1]
assert '# {{lb|en|transitive|also|figuratively}} To [[flow#Verb|flow]] under some [[surface#Noun|surface]].' in wt
assert 'volume=56|page=154' in wt and 'to \'\'\'undercurrent\'\'\' the Stock Exchange' in wt
model='stage643:model:curr:en:french-pivot:current-lexicalized-adjective'
anchor,=[r for r in prior if r['reference']=='countercurrent\tadj' and r.get('model_reference')==model]
assert anchor['anchor_membership']=='et11:membership:3251'
out={x:anchor[x] for x in ('family','language','anchor_membership','anchor_reference','anchor_payload_sha256','model_reference','canonical_changes')}
out.update(census_key=u['census_key'],source=u['slot']['source'],reference=u['reference'],
    evidence_status='documentary_formation_only',attestation_reading='figurative_transitive',literal_directly_attested=False,documented_scope='Only the attested figurative application included by the archived sole slot. Literal independent verbal usage is not established by this witness.',
    source_urls=['https://iiif.archive.org/iiif/the-electrical-review-56$175/full/1600,/0/default.jpg',
                 'https://en.wiktionary.org/w/index.php?oldid=94576065',
                 'https://wehd.com/98/Undercurrent.html',
                 'https://www.merriam-webster.com/dictionary/current'],
    route='1905 Electrical Review, vol. 56 no. 1418, printed p.154 right column, directly uses the transitive verb figuratively, which is expressly included by the original sense label. NED1926 documents the transparently prefixed independent noun, with figurative undertone by 1817; the source does not prove whether the verb is direct conversion of that noun or separately formed on already lexicalized current. Either analysis preserves intact CURR and the previously formed -ent model; later English under- and conversion are not a first operation on the root. Documentary only, no frequency transfer or separate literal attestation.')
a.output.mkdir(exist_ok=False)
v.main(q,d1,d2,a.prior,a.output/'baseline')
before=json.loads((a.output/'baseline/receipt.json').read_bytes())
assert before['cumulative_documentary_scopes']==502 and before['residual_by_language']=={'en':42,'de':7}
def enc(xs):return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in xs).encode()
delta=enc([out]);(a.output/'proof-extension.jsonl').write_bytes(delta)
joined=a.output/'cumulative119.jsonl';joined.write_bytes(a.prior.read_bytes()+delta)
v.main(q,d1,d2,joined,a.output/'verified')
after=json.loads((a.output/'verified/receipt.json').read_bytes())
assert after['cumulative_documentary_scopes']==503 and after['residual_by_language']=={'en':41,'de':7}
rest=[x for x in allq if v.indexkey(x) not in known|{v.indexkey(u)}]
assert len(rest)==48 and hashlib.sha256(enc(rest)).hexdigest()==after['residual_jsonl_sha256']
(a.output/'remaining-receipt.json').write_bytes(enc([dict(after,source_input_pins=inputs,linked_existing_models=476,distinct_etymons=27,protected_changes=False,frequency_changed=False,ranking_changed=False)]))
def hold(i,f,refs,blocked):
    r=scope(i,0,f)
    return dict(scope_key=[r['family'],r['census_key'],r['slot']['source']],reference=r['reference'],source_urls=refs,blocked=blocked,counts_as_resolved=False,canonical_changes=False)
formgate=[
 hold(551377,'et11:family:nasc',['https://anglo-norman.net/entry/naif','https://www.gutenberg.org/ebooks/673'],'AND explicitly distinguishes the feminine bondwoman from the male reading and ties both to nativus. English neif does not retain the approved nat- surface, and the witness does not create an approved ne- alternant. Do not equate the separate homograph fist.'),
 hold(11264,'et11:family:vac',['https://wehd.com/101/Void_sb2.html','https://wehd.com/101/Voidee.html'],'NED names void n.2 an abbreviation of voidee; the deeper presumed A-F participle and the vac-related route do not supply a certified undeformed vac reflex. NED also records initial ambiguity in shortening mechanism; do not borrow the empty-space noun reading.')]
(a.output/'form-gates.jsonl').write_bytes(enc(formgate))
