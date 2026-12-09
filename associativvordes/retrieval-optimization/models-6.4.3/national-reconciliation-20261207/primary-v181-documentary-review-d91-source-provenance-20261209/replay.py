#!/usr/bin/env python3
"""Check retained archive identities and immutable lookup revision content."""
import gzip,hashlib,json,sys
from pathlib import Path
src,out=map(Path,sys.argv[1:])
def sha(b):return hashlib.sha256(b).hexdigest()
def write(n,d): (out/n).write_text(json.dumps(d,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n',encoding='utf-8')
f=(src/'frontier.gz').read_bytes()
expected='c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e'
if sha(f)!=expected: raise ValueError('frontier drift')
front=json.loads(gzip.decompress(f))
ends=['family','reference','language','census_key','source']
wanted={(110454,3),(578819,0),(126069,2),(126069,3),(126069,4)}
exact={tuple(x['source'][1:3]):{k:x[k] for k in ends} for x in front if tuple(x['source'][1:3]) in wanted}
if len(front)!=52 or exact.keys()!=wanted or len({(x['family'],x['census_key'],tuple(x['source'])) for x in exact.values()})!=len(wanted):
    raise ValueError('incorrect archived scope identity')
all_revs={}
for file in ('api-952644.json','api-5040025.json'):
    data=json.loads((src/file).read_text())
    for page in data['query']['pages'].values():
        for r in page['revisions']:
            i=r['revid']
            if i in all_revs: raise ValueError('duplicate revision')
            text=r['slots']['main']['*']
            all_revs[i]=(page['title'],r['timestamp'],text)
ids=[952644,1972071,10713588,5040025]
if set(all_revs)!=set(ids):raise ValueError('unexpected MediaWiki revisions')
rev=[]
for i in ids:
    title,time,text=all_revs[i]
    if i==5040025:
        if title!='Mirakelfrucht' or time!='2016-07-06T10:11:36Z':raise ValueError('wrong taxonomic origin')
        loc=[k for k,s in enumerate(text.splitlines(),1) if 'Heidekrautgewächs' in s]
        if loc!=[28,37]:raise ValueError('failed rank label comparison')
    else:
        if title!='kontextsensitiv':raise ValueError('wrong lexical source')
        d=[(k,l) for k,l in enumerate(text.splitlines(),1) if 'kontextsensitive Sprache:' in l]
        g=[(k,l) for k,l in enumerate(text.splitlines(),1) if 'kontextsensitive Grammatik:' in l]
        if len(d)!=1 or len(g)!=1 or 'kontextfreien Grammatik' not in d[0][1] or 'kontextsensitive Ersetzungsregeln' not in g[0][1]:
            raise ValueError('failed exact contradiction replay')
        ref='[3]' if i==10713588 else '[2b]'
        if ref not in d[0][1]:raise ValueError('changed cross-reference')
        loc=[g[0][0],d[0][0]]
    rev.append(dict(revid=i,title=title,timestamp=time,wikitext_sha256=sha(text.encode()),text_lines=loc,
                    url=f'https://de.wiktionary.org/wiki/Spezial:Permanentlink/{i}'))
out.mkdir()
base=dict(canonical_changes=False,counted_resolution=False,model_reference=None,frequency_transferred=False)
result=[
 dict(base,scopes=[exact[(110454,3)]],status='archived_source_error_retained',
  finding='The contradictory word occurs in the first public revision and remains through a renumbered internal cross-reference. The referenced rule class is context-sensitive, not context-free. The independently documented correct definition is not a new inference about an independent context-free sense. Preserve exact archived gloss; a clean successor needs authorization.',
  revision_evidence=rev[:3],
  independent_source='https://www.tu-braunschweig.de/fileadmin/Redaktionsgruppen/Institute_Fakultaet_1/TCS/Theo2/skript_theoinf2.pdf#page=9'),
 dict(base,scopes=[exact[(578819,0)]],status='archived_source_error_retained',
  finding='First public revision has the erroneous Ericaceae family label in both the definition and hypernyms. Independent botany establishes the distinct Sapotaceae family in Ericales. The error predates the extraction; do not treat it as a different species or silently rewrite.',
  revision_evidence=rev[3:],
  independent_sources=['https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A789924-1',
    'https://www.uni-ulm.de/fileadmin/website_uni_ulm/nawi.inst.240/nutzpflanzen2012/thomas_maurer_2012.pdf#page=1']),
 dict(base,scopes=[exact[(126069,i)] for i in [2,3,4]],status='shared_deep_root_not_established',
  finding='The Academy historical dictionary distinguishes the Latin stadium transmission from an unresolved Greek etymology. It reports a common proposal of remodeling from Argive spadion associated with pull, influenced by the standing adjective. This is a credible alternative, not a basis for a definitive distinct-root exclusion. It affects all three hypothesized stadium readings, even if a more recent donor is fixed.',
  usage='Geikie 1895 English stage corresponds to French stade in a 1901 Belgian table citing Geikie and Steinmann; it does not prove that the later English spelling stade was borrowed in that direction. Exact 1961 glacial stade usage does not itself settle donor or deeper ancestry.',
  source_urls=['https://ewa.saw-leipzig.de/articles/136750/de',
    'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionaries.v1%3Alsj-n96160/',
    'https://en.wikisource.org/wiki/The_Classification_of_European_Glacial_Deposits',
    'https://biblio.naturalsciences.be/rbins-publications/bulletin-de-la-societe-belge-de-geologie/015%20-%201901/bsbg_15_1901_pv_1901_03_19.pdf#page=43',
    'https://pubs.usgs.gov/pp/0424d/report.pdf#page=134'])
]
write('holds.json',result)
write('receipt.json',dict(schema='interal-v181-d91-hold-replay/1',frontier_sha256=expected,
    evidence_sha256=sha((out/'holds.json').read_bytes()),exact_scopes=len(exact),remaining=52,documented=499,new_bindings=0,canonical_changes=False))
