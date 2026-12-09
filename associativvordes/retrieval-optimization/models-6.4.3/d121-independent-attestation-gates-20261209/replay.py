#!/usr/bin/env python3
"""Replay exact V181 evidence exclusions without imposing a lexical rejection."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('worklist','absolut','aftermarket','german-extract','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(b):return hashlib.sha256(b).hexdigest()
assert sha(a.worklist.read_bytes())=='37d66ace0dd6db65786de63ae1b1e19b7155222afddc5751b5a67cda117e5426'
assert sha(a.german_extract.read_bytes())=='1cc5dbe0cdf6330fe08be753fcea21df304e278d67e54c6035c482fa2701f188'
w=json.loads(a.worklist.read_bytes())
def scope(id,meaning):
    r,=[r for r in w['records'] if r['scope_key'][2][1:3]==[id,meaning]]
    assert not r['counts_as_resolved'] and not r['canonical_model_bound_here']
    return r['scope_key']
def revision(path,j,pin,title,q,section=None):
    rows=[r for p in json.loads(path.read_bytes())['query']['pages'].values() for r in p['revisions'] if r['revid']==j]
    r,=rows; raw=r['slots']['main']['*']
    assert sha(raw.encode())==pin and (not section or section in raw)
    text=raw.split(section,1)[1] if section else raw
    assert (q in text) if q else (not section and '===Verb===' not in text)
    if section: assert not any(l.startswith('#*') for l in text.splitlines() if not l.startswith('===See also'))
    return dict(id=j,date=r['timestamp'],content_sha256=pin,url=f'https://en.wiktionary.org/w/index.php?title={title}&oldid={j}')
de,=[r for r in json.loads(a.german_extract.read_bytes()) if r['row']==110454]
assert de['lang_code']=='de' and de['word']=='kontextsensitiv' and len(de['senses'])==4
assert 'von einer kontextfreien Grammatik ([3]) erzeugt' in de['senses'][3]['glosses'][0]
out={'schema':'stage643-v181-d121-source-gate/1','checkpoint':'e0d51c59f719b1de878a6c819d6fe204bc5bc4d0',
'v181_documented':w['cumulative_documented'],'v181_open':w['residual_count'],'observed_frequency_changed':False,
'ranking_changed':False,'canonical_changes':False,'counted_acceptance_delta':0,
'findings':[
 {'scope_key':scope(9402983,0),'lemma':'Absolutzahlung','status':'exact_independent_attestation_unverified',
  'revisions':[
   revision(a.absolut,76817424,'141489a8feccfce51b0062a8a8dcaf540835c83aa2e53fcee730bf8949603afa','Absolutzahlung','[[absolute]] [[payment]]'),
   revision(a.absolut,76825956,'1cf196c37d4c4409cfe864c7cda92c5abcc944aa88f2cea63c36cfa7568db2b5','Absolutzahlung','{{compound|de|absolut|Zahlung')],
  'result':'First English Wiktionary entry gives an uncited translation. The following day proposes a plausible compound, still without attestation. In the complete pinned German Wiktionary extract no exact title was found, agreeing with the independent lexicographic search. Search hits for the different accented counting noun are not evidence of payment. This is not a negative membership decision or a numeric upper.'},
 {'scope_key':scope(133145,0),'lemma':'aftermarket (verb)','status':'exact_independent_attestation_unverified',
  'revisions':[
   revision(a.aftermarket,51738517,'6e9dbbbb17ab001aa1f5335e3940a03b07e57b41c8fd34457be5f93e1b2417e3','aftermarket',None),
   revision(a.aftermarket,58496326,'a3898ab25bb27fb08ad27adc63c553963338979b6f8a739c2059b06724942fbb','aftermarket','surrounding capital purchases of equipment and of software','===Verb==='),
   revision(a.aftermarket,59404947,'8beb8f7321c7d415c8336d1dea56fee51479bce4b758fcf92b0a7f781033fd0f','aftermarket','To sell goods or services in the aftermarket.','===Verb==='),
   revision(a.aftermarket,90596381,'d64b80631acb06b8f0296fb9da5e608c4a95de8b6a1245524573be1382b0c783','aftermarket','To sell goods or services in the aftermarket.','===Verb===')],
  'matched_context_negative_controls':['https://www.sec.gov/Archives/edgar/data/1378950/000137895025000133/prts-20250927x10q.htm','https://patents.google.com/patent/US20080183633A1/en'],
  'result':'The verb is a separately added and uncited 2020 claim. The first formulation concerned equipment and software capital purchases; it broadened in May 2020. Older noun usage cannot establish it. An independent targeted search recovered normal commercial usages where the verbal head is sell, with aftermarket a modifier or noun. No exact attestation, lexical exclusion, or frequency zero is established.'},
 {'scope_key':scope(485358,0),'lemma':'infractible (capable of being broken)','status':'wrong_homograph_guard',
  'sources':['https://upload.wikimedia.org/wikipedia/commons/4/45/All_the_Sad_Young_Men_%281926%29.pdf#page=29','https://www.merriam-webster.com/dictionary/infractible','https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language-_prepared_under_the_superintendence_of_William_Dwight_Whitney_%28IA_centurydictipt1100whituoft%29.pdf#page=111'],
  'result':'Direct 1926 Fitzgerald original confirms the citation Merriam-Webster uses in the opposite inviolable reading. Do not treat it as a new independent usage for the archived breakable adjective; the separate directional draft from D106 is retained.'},
 {'scope_key':scope(110454,3),'lemma':'kontextsensitiv (formal language)','status':'confirmed_archive_source_editorial_issue',
  'german_archive_compressed_sha256':'3405adc801ae68406304f9317421d3df6bca74ffcaa041a88afc44c5a5debcbe',
  'exact_source_row_sha256':de['sha256'],'source_row':de['row'],'source_sense_position':3,
  'result':'Exact source article confirms the erroneous necessary condition is in the numbered fourth gloss in the frozen archive itself. Indexed modern mirrors are not evidence of a separate use.'}]}
assert (out['v181_documented'],out['v181_open'])==(503,48)
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
