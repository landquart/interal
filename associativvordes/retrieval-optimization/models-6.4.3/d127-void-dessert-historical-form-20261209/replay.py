"""Reproduce the exact historical dessert noun note against V181."""
import hashlib,json,sys
from pathlib import Path
w,p,d=map(Path,sys.argv[1:])
def sha(x):return hashlib.sha256(x.read_bytes()).hexdigest()
pins={s:sha(p/s) for s in ('oed.txt','304.jpg','307.jpg')}
assert pins=={
'oed.txt':'49a80d73a1bd4c9078d7834f8363e62b9b0c07775b6357c8c6341c063fa6765f',
'304.jpg':'f9e3acc7b77e38272a181244fdfb04a077d185005b98c3a845aa11e8d02700ce',
'307.jpg':'f40b3d5c716d3432afc9d4a845b777bf68ec00a56f413ce4cf665a4610964a78'}
ocr=p.joinpath('oed.txt').read_text()
a=ocr.split('through misunderstanding the spelling voide.',1)
assert len(a)==2 and 'brought a void of spice and comfets' in a[1][:750]
assert 'with reference app. to the withdrawing' in ocr
row,=[x for x in json.loads(w.read_bytes())['records'] if x['scope_key'][2][1:3]==[11264,0]]
assert row['route']=='deformation_or_clipping' and not row['counts_as_resolved']
out={
 'archive_scope':row['scope_key'],'word_pos':'void, noun',
 'documented_exact_dessert_origin':'NED1 treats this noun as a shortening of voidee; it suggests a mistaken reading of voide as a possible mechanism. Voidee itself is attributed to a reconstructed Anglo-French participle of voider.',
 'not_the_ordinary_noun':'Voidee shortening is distinct from the ordinary English void noun. Use the historically exact subentry, not matching spelling.',
 'root_form_gate':'The documented short form has no clear surviving dorsal VAC consonant, unlike fanac, which retains /k/ from the historical AG root. This is a deformation caution, not proof of an unrelated etymon or deletion of an indexed membership.',
 'frozen_worklist_sha256':sha(w),'source_pins':pins,
 'citations':{
 'unedited_ned_p286_exact_void_subentry':'https://iiif.archive.org/iiif/oedxbarch$304/full/1300,/0/default.jpg',
 'unedited_ned_p289_voidee':'https://iiif.archive.org/iiif/oedxbarch$307/full/1300,/0/default.jpg',
 'anglo_norman_verb':'https://anglo-norman.net/entry/voider_2',
 'tlf_related_adjective_history':'https://www.cnrtl.fr/definition/Vide'
 },
 'v181_documented_unchanged':505,'v181_remaining_unchanged':46,
 'counts_as_resolved':False,'canonical_mutations':0,'frequency_writes':0
}
d.write_text(json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
