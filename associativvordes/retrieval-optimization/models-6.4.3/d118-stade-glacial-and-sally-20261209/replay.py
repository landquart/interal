#!/usr/bin/env python3
"""Add evidence notes for two exact independent archived English senses."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('worklist','ned-scan','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in [('worklist',a.worklist),('ned_scan',a.ned_scan)]}
assert pins=={'worklist':'ab5f4b33c30fde46bfa94d7873057c1f2f524f051c3060036e80693c6d1ff225','ned_scan':'34df29de625b19193f1b25001c828265020f53d6d3f8dc59d591f3e60b468281'}
w=json.loads(a.worklist.read_bytes())
def scope(id,meaning,family):
    r,=[r for r in w['records'] if r['scope_key'][0]==family and r['scope_key'][2][1:3]==[id,meaning]]
    assert not r['counts_as_resolved'] and not r['canonical_model_bound_here']
    return r['scope_key']
out={'schema':'stage643-v181-two-independent-technical-scope-notes/1','pins':pins,
     'archived_count':w['cumulative_documented'],'remaining':w['residual_count'],
     'findings':[
       {'scope_key':scope(31013,4,'et11:family:salv'),
        'reference':'sally, wool grip on a bell rope','sources':[
          {'url':'https://iiif.archive.org/iiif/oed8barch$65/full/1600,/0/default.jpg','locus':'NED1 S–Sh printed pp.54–55, sally nouns 1 and 2, especially n.2 §2 on p.55',
           'finding':'Primary lexicographic scan separates noun 2 §1 (bell movement, citations from 17th century) and §2 (wool grip, Batchelor 1809 p.142, Troyte 1869 and Hardy 1871). Only tentatively traces noun 2 as a whole to noun 1 §7 (leaping movement).'},
          {'url':'https://www.gutenberg.org/files/18567/18567-h/18567-h.htm','locus':'Tintinnalogia, whole-pulls discussion',
           'finding':'Primary earlier bell-movement use; not the grip sense.'},
          {'url':'https://kcacr.org.uk/wp-content/uploads/2018/10/Look-to-Autumn-2018.pdf#page=15','locus':'Fraser Clift, member of the Kent County Association of Change Ringers',
           'finding':'Separates the chronology and considers transfer from handstroke to grip. Questions 1809 date only because not found in period bell books; the NED scan identifies Batchelor\'s dialect analysis, not a ringing manual.'}],
        'decision':'Likely handstroke to grip metonymy, possibly from the leap branch; no confirmed documentary SALV relation, and probable alternatives alone do not satisfy the exact resolved-etymon gate.'},
       {'scope_key':scope(126069,4,'et11:family:st'),
        'reference':'stade, glacial episode of secondary advance','sources':[
          {'url':'https://quaternary.stratigraphy.org/definitions/history-climatostratigraphy','locus':'International Commission on Stratigraphy, definitions and later origin qualification',
           'finding':'Exact secondary advance sense; specialist history explicitly qualifies the donor as uncertain and favors French stade for the latter terms.'},
          {'url':'https://pubs.usgs.gov/pp/0262/report.pdf#page=83','locus':'Flint 1955, printed pp.76–77',
           'finding':'Verified the early conceptual precedent uses substage rather than stade. A primary semantic parallel is not an etymological attestation.'},
          {'url':'https://archive.epa.gov/region5/waste/clintonlandfill/web/pdf/cl_183.pdf#page=4','locus':'Historical account of geological terminology and definition',
           'finding':'Documents formal North American adoption in the 1961 Code and later discriminates geologic-climate nomenclature.'}],
        'decision':'French stade is the leading near-donor hypothesis, not a proven historical direction; neither older English journey and disease senses nor an assumed deepest Greek root may fill the exact ST model.'}],
     'counted_acceptance_delta':0,'canonical_changes':False,'frequency_changed':False,'rank_changed':False}
assert (out['archived_count'],out['remaining'])==(502,49)
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
