#!/usr/bin/env python3
"""Check clipped donor scenarios without placing them on the accepted ledger."""
import argparse,gzip,hashlib,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','frontier','registry','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'checkpoint':'b6ed6ea3ababfe366abef6a1e14aab7e399151af0972e683d98bd8e00ce380ae',
      'frontier':'c5c4e17a2a027af5b109b8fa29c7307510ad544ebe3dae8e81de4efac5d71d8e',
      'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'}
def digest(b):return hashlib.sha256(b).hexdigest()
for k,h in pins.items():
    with getattr(a,k).open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=h:raise ValueError(k)
q=[json.loads(line) for line in gzip.decompress(a.checkpoint.read_bytes()).splitlines()]
f=json.loads(gzip.decompress(a.frontier.read_bytes()))
allslots={(x['family'],x['census_key'],tuple(x['slot']['source'])):x for x in q}
assert len(allslots)==len(q)==551
reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
details={
 (9714,0):{'anchor_id':'et11:membership:1780','anchor_word':'animation','family':'et11:family:anim',
 'model':'stage643:model:anim:en:-ation:process','historical_first':'-ation:process',
 'lost_segment':'productive -ation as a whole; no visible intact English productive suffix in anime',
 'retained_root':'historically traced anim- spelling and /n,m/ phonological skeleton',
 'attested_scope':'animated work originating in Japan regardless of style',
 'scope_note':'Digital Daijisen explicitly gives the English loan as Japanese animated works and the Japanese word as clipping of animation. Nihon Kokugo Daijiten independently gives the same clipping. Yoshimoto’s historical analysis of Mori 1966 documents continued application to the medium and to individual works in Japan, including imported works; the specific English loan convention rather than Japanese general sense supports this exact scope.',
 'sources':['https://kotobank.jp/word/%E3%81%82%E3%81%AB%E3%82%81-3206684','https://www.merriam-webster.com/dictionary/anime',
 'https://www.tandfonline.com/doi/pdf/10.1080/17564905.2025.2610168#page=15','https://www.oxfordlearnersdictionaries.com/definition/english/animation'],
 'limits':'No extension to art-style or origin-independent English sense, nor same numeric frequency as the process anchor. Independent reviewer confirmed direct historical inheritance but distinguished the retained root from the lost full formative.'},
 (527868,0):{'anchor_id':'et11:membership:1545','anchor_word':'activity','family':'et11:family:ag',
 'model':'stage643:model:ag:en:latin-pivot:activus','historical_first':'-iv',
 'lost_segment':'remainder of activity after ac-, including the dental and the formative -iv',
 'retained_root':'the ac- spelling of the source is preserved; whether this reduced and no longer cluster-adjacent reflex suffices for AG remains unsettled',
 'attested_scope':'activity of science-fiction fans',
 'scope_note':'Franson explicitly expands the head as fan activity; period Orion shows full and clipped forms. These exact witnesses establish shortening but not a verified admissibility ruling on the resulting bare ac reflex.',
 'sources':['https://www.fanac.org/Fannish_Reference_Works/FandBook/FandBook.html','https://www.fanac.org/fanzines/Orion/Orion29.pdf#page=32',
 'https://www.alatius.com/ls/index.php?l=Active'],
 'limits':'No transfer to unrelated AG models or use of a separately unproved pronunciation. The independent German Datei case retained the actual first formative, unlike these English cases.'}}
out=[]
for ids,d in details.items():
    found,=[x for x in f if tuple(x['source'][1:3])==ids]
    k=(found['family'],found['census_key'],tuple(found['source']))
    exact=allslots[k]
    assert found['blocker_category']=='deformation_or_clipping' and exact['slot']['status']=='undecided' and not exact['slot']['holds']
    target,=reg.execute('select payload from membership where id=?',(d['anchor_id'],)).fetchone()
    anchor=json.loads(target)
    assert (anchor['family'],anchor['word'],anchor['documented_model'],anchor['documented_first_component'])==(d['family'],d['anchor_word'],d['model'],d['historical_first'])
    out.append(dict(d,exact_key=[k[0],k[1],list(k[2])],exact_archived_glosses=exact['slot']['glosses'],
        existing_anchor_payload_sha256=digest(target.encode()),formation_basis_documented=True,
        binding_certified=False,model_rule_unresolved='whether historical formative may be fully absent in an external clipped candidate',
        canonical_member_id=None,selected_representative=None,frequency_transferred=False))
reg.close()
a.output.write_text(json.dumps({'schema':'stage643-national-clipped-donor-scenarios/1','pins':pins,'records':out,
   'canonical_changes':False,'counted_acceptance_delta':0},ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n')
