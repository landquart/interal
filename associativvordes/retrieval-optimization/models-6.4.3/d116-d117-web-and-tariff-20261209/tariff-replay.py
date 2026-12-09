#!/usr/bin/env python3
"""Add the exact tariff evidence without mutating an archival gloss or model."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('worklist','tariff-scan','output'): p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
pins={'worklist':sha(a.worklist),'tariff_scan':sha(a.tariff_scan)}
assert pins=={'worklist':'ab5f4b33c30fde46bfa94d7873057c1f2f524f051c3060036e80693c6d1ff225','tariff_scan':'d05d056c778bcaa537c46b553453dd2fe32e97057dfc0e9d4349e12f9326115a'}
q=json.loads(a.worklist.read_bytes())
record,=[r for r in q['records'] if r['scope_key'][0]=='et11:family:st' and r['scope_key'][2][1:3]==[126072,0]]
assert q['residual_count']==49 and q['cumulative_documented']==502 and not record['counts_as_resolved']
out={
 'schema':'stage643-v181-stade-textile-counterevidence/1','pins':pins,'scope_key':record['scope_key'],
 'candidate_french_tariff_counterpart':{
   'edition':1725,'printed_page':115,'scan_leaf':150,'category':'import duties',
   'form':'Ostades & demies ostades','material':'type of serge','units_per_piece':18,'duty_livres':8,
   'date_of_cited_england_prohibition':'1701-09-06',
   'scan_url':'https://iiif.archive.org/iiif/cihm_18788$150/full/1000,/0/default.jpg'},
 'english_witness':{'year':1714,'page':82,'rate_as_printed_in_NED':'08 00','units_per_piece':18,
   'source_url':'https://wehd.com/88/Stade4.html','original_witness_viewed':False},
 'etymology_sources':[
   {'locus':'Cotgrave, 1611, s.v. Ostade','finding':'Equates French ostade with English worsted/woosted.',
    'url':'https://en.wikisource.org/wiki/Page:A_dictionarie_of_the_French_and_English_tongues_-_Cotgrave_-_1611.djvu/682'},
   {'locus':'FEW 17 p.612b','finding':'Indexes French ostade under Worsted.',
    'url':'https://lecteur-few.atilf.fr/index.php/site/rechercheAvancee/Entree_sort/ent_loc.desc/Entree_page/5506'},
   {'locus':'Schweickard, primary historical research','finding':'Worstead place name > English cloth name > French ostade, with delabialization of initial wo-.',
    'url':'https://www.degruyterbrill.com/document/doi/10.1515/zrp-2026-0051/html'},
   {'locus':'North Norfolk council local place-name analysis','finding':'Worstead contains Old English stede; do not treat it as necessarily distinct at the level of deep ancestry.',
    'url':'https://www.north-norfolk.gov.uk/media/CONA_DOC/CONA_122_1_A.pdf#page=5'}],
 'interpretation':'Matching textile and tariff quantity and rate provide a concrete alternative to the putative German place-name identification. The later French printed witness and NED English excerpt do not by themselves establish the actual translated edition, the reason for the missing initial O, or an English phrase explicitly denoting origin in the German town.',
 'other_attestations_and_models_changed':False,'archives_changed':False,'canonical_changes':False,
 'observed_frequency_changed':False,'rank_changed':False,'counted_acceptance_delta':0,
 'remaining':'Recover exact English context or a pre-1714 matching French witness. An editorial gloss correction would be a separate proposal, with first formative and root preservation evaluated anew.'
}
a.output.write_text(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
