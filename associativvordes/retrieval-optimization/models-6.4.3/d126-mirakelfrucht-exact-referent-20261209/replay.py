"""Reproduce the exact Mirakelfrucht correction without changing V181."""
from pathlib import Path
import hashlib,json,re,sys

path, archive, dst = map(Path,sys.argv[1:])
def pin(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()
w=json.loads(path.read_bytes())
x,=[r for r in w['records'] if r['scope_key'][2][1:3]==[578819,0]]
assert x['route']=='sense_conflict' and x['counts_as_resolved'] is False
bern=archive/'bern.html'
ikw=archive/'ikk.pdf'
assert pin(bern)=='86f11d30d6aaaf5a3bdd41a59de40a7ccbc91ed4995eb26a14d2a780b8e93082'
assert pin(ikw)=='9b070f078605e4155cccfdc440d95fa6b31bda093ce2a70afaa5b61b2f44e710'
assert re.search(r'Wunderbeere\s+oder\s+Mirakelfrucht',bern.read_text())
assert re.search(r'Mirakelfrucht\s+SYNSEPALUM DULCIFICUM', (archive/'ikk.txt').read_text())
assert re.search(r'SYNSEPALUM DULCIFICUM\s+Wunderbeere;\s+Mirakelfrucht',(archive/'ikk.txt').read_text())
out={
 'archived_scope':x['scope_key'],
 'source_pins':{'worklist':pin(path),'bern_html':pin(bern),'ikw_pdf':pin(ikw)},
 'accepted_v181':505,'remaining_v181':46,'additional_accepted':0,
 'membership_changed':False,'frequency_written':False,
 'verified_referent': 'Synsepalum dulcificum, whole plant',
 'verified_family_label': 'Sapotaceae',
 'frozen_label_in_conflict': 'Heidekrautgewächs (Ericaceae)',
 'compound':{'surface':'Mirakel + Frucht','anchor':'et11:membership:7464','model':'stage643:model:mir:de:latin-pivot:miraculum','english_calque_direction_proved':False,'assigned':False},
 'reason_not_accepted':'The certified terminology establishes the German plant name and constituent. The archived gloss explicitly asserts a different botanical family. A corrected sense/display proposal is recorded separately, but the archived assertion is not overwritten or marked wholly confirmed.',
 'sources':{
 'bern':'https://www.boga.unibe.ch/der_garten/bluehende_pflanzenvielfalt/2023/index_ger.html',
 'ikw_2013_glossary':'https://www.ikw.org/fileadmin/IKW_Dateien/downloads/Schoenheitspflege/2013_Kos_Inh_Funk.pdf',
 'cole_2010_pp223_561':'https://link.springer.com/book/10.1007/978-3-8274-2586-7',
 'botanical_taxonomy':'https://powo.science.kew.org/taxon/urn%3Alsid%3Aipni.org%3Anames%3A789924-1'
 }
}
dst.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
