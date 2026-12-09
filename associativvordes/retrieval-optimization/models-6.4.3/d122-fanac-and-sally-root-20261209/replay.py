#!/usr/bin/env python3
"""Replay two exact root decisions without writing a membership or a frequency."""
import argparse,hashlib,importlib.util,json
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','archive-extract','weekley','ned','latin-grammar','fanspeak','methodology','output'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
vpath=a.checkpoint/'validator.py'; prior=a.checkpoint/'cumulative119.jsonl'
pins={k:sha(p) for k,p in (('validator',vpath),('prior',prior),('archive_extract',a.archive_extract),
      ('weekley',a.weekley),('ned',a.ned),('latin_grammar',a.latin_grammar),('fanspeak',a.fanspeak),('methodology',a.methodology))}
assert pins=={
'validator':'22ac1db9c2ebf141066733c312ef7a8b9d86ce262790329bc5f3fc6cf9db7384',
'prior':'59d3dde8a61133f8af71d5912452dff3545cfe8050e0e845c97923ed30b60335',
'archive_extract':'d2ece14439973d426ad21427b5f48a66e146fb577e808947850d48522d779884',
'weekley':'1a657ea0341d5b79cd340d5ad0aee9acac7351d6e26d416a4251c8680f7de822',
'ned':'34df29de625b19193f1b25001c828265020f53d6d3f8dc59d591f3e60b468281',
'latin_grammar':'3b97fa9d0aeeafdcc1f049ee9e55997e6debf5a8a23d01aa2118c060a810a74f',
'fanspeak':'3e8ed78d5bb757441f1551d3183b37d42d87271b33e956f6299aba45be333729',
'methodology':'2870f54af9ace3200707fa967fe99b040da825e9eb5dbbeeb6db15b5022a3d4c'}
assert '<b>g</b> before <b>s</b> or <b>t</b> becomes <b>c</b>' in a.latin_grammar.read_text(encoding='latin1')
fansec=a.fanspeak.read_text(encoding='latin1').split('name="fanac"',1)[1].split('name="fan_club"',1)[0]
assert '"fan" and "activity."' in fansec
sp=importlib.util.spec_from_file_location('v181_validator',vpath)
v=importlib.util.module_from_spec(sp);sp.loader.exec_module(v)
q=a.checkpoint/'remaining.jsonl.gz'; d1=a.checkpoint/'d1.gz'; d2=a.checkpoint/'d2.jsonl'
old=v.load(prior);allq=v.load(q); known={v.indexkey(x) for x in v.load(d1)+[r for r in v.load(d2) if r['research_status']=='documented_model_reference']+old}
archive={(r['row'],r['slot']):r for r in json.loads(a.archive_extract.read_bytes())}
def scope(i,m,f):
    row,=[r for r in allq if r['family']==f and r['slot']['source'][1:3]==[i,m]]
    assert row['slot']['status']=='undecided' and not row['slot']['holds'] and v.indexkey(row) not in known
    assert row['slot']['glosses']==archive[i,m]['glosses']
    return dict(family=f,census_key=row['census_key'],source=row['slot']['source'],reference=row['reference'],
                language=row['language'],canonical_changes=False,raw_entry_row_sha256=archive[i,m]['row_sha256'])
fan=scope(527868,0,'et11:family:ag')
f_raw=archive[527868,0]
assert f_raw['etymology_text']=='Shortened fan + activity.' and f_raw['glosses']==['The activity of fans, particularly of science fiction.']
assert 'fan activity (Fanac)' in f_raw['source_examples'][0]['text']
an,=[x for x in old if x['reference']=='myoactivity\tnoun' and x.get('anchor_membership')=='et11:membership:1545']
assert an['anchor_payload_sha256']=='b54f92ca5770aab9a4671e4c5150d8baacf2c82ee6187342032169a66b673439'
fan.update({k:an[k] for k in ('anchor_membership','anchor_payload_sha256','anchor_reference','model_reference')})
fan.update(evidence_status='documentary_formation_only',
    documented_root_reflex='ac /æk/ from clipping the initial part of English activity; its /k/ continues root /g/ in the documented ag-/ac- alternation.',
    documented_first_component='-iv (historical attached formation; not a claim that the clipping retains it)',
    route='Bloch explicitly expands Fanac to fan activity in 1956; independent Chicon fandom glossary confirms origin. Latin ag-tos > actus demonstrates the boundary: the dorsal c/k continues root g and t is the participial extension, not a second consonant of the root ag-. English clipping preserves the borrowed ac /æk/ sequence and cuts the dental and remainder of activity. The Latin phonetic change applies in the older source, not a new unconditioned g-to-k shift in the English clipping. Assign only the audited historical activity model, consistent with documented clipping treatment; no frequency inheritance.',
    source_urls=['https://s3.us-west-1.wasabisys.com/luminist/SF/FSF/FSF_1956_09.pdf#page=59',
                 'https://7.chicon.org/fanspeak.php#fanac',
                 'https://titus.uni-frankfurt.de/didact/idg/idgphon.htm',
                 'https://www.gutenberg.org/files/15665/15665-h/15665-h.htm',
                 'https://www.merriam-webster.com/dictionary/activity'])
sal=scope(31013,4,'et11:family:salv')
r=archive[31013,4]
assert r['glosses']==['A tufted woollen part of a bellrope, used to provide grip when ringing a bell.'] and 'salīre' in r['etymology_text'] and not r['source_examples']
sal.update(evidence_status='documentary_distinct_etymon_only',model_reference=None,
    family_etymon='Latin salvus / salvare',attested_etymon='French saillie / saillir, from Latin salīre (leap), exact grip reading attributed by Weekley',
    route='Weekley 1921 printed column 1270 expressly includes the exact wool grips under the leap etymology; the frozen archive places the exact grip sense under the same French saillie / Latin salīre article. NED1914 dates the exact rope grip separately and proposes the same leaping family with a qualifier; this confirms competing degree of confidence, not a rival SALV analysis. Whether the exact intermediate was the bell motion is not certified: earlier documentary references may already denote a grip. This specific proof is separate from other sally senses and disregards spelling alone. No canonical deletion.',
    source_urls=['https://iiif.archive.org/iiif/cu31924027421712$660/full/1550,/0/default.jpg',
                 'https://iiif.archive.org/iiif/oed8barch$65/full/1600,/0/default.jpg',
                 'https://www.gutenberg.org/files/18567/18567-h/18567-h.htm'])
a.output.mkdir(exist_ok=False)
v.main(q,d1,d2,prior,a.output/'baseline')
before=json.loads((a.output/'baseline/receipt.json').read_bytes())
assert before['cumulative_documentary_scopes']==503 and before['residual_by_language']=={'en':41,'de':7}
def enc(xs):return ''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in xs).encode()
delta=enc([fan,sal]);(a.output/'proof-extension.jsonl').write_bytes(delta)
joined=a.output/'cumulative122.jsonl';joined.write_bytes(prior.read_bytes()+delta)
v.main(q,d1,d2,joined,a.output/'verified')
after=json.loads((a.output/'verified/receipt.json').read_bytes())
assert after['cumulative_documentary_scopes']==505 and after['residual_by_language']=={'en':39,'de':7}
rest=[x for x in allq if v.indexkey(x) not in known|{v.indexkey(fan),v.indexkey(sal)}]
assert len(rest)==46 and hashlib.sha256(enc(rest)).hexdigest()==after['residual_jsonl_sha256']
anime=scope(9714,2,'et11:family:anim'); ar=archive[9714,2]
assert ar['example_count']==1 and 'looks like the anime' in ar['source_examples'][0]['text']
anime.update(counted_resolution=False,gate='The 2026 quote uses anime in English about the American Nickelodeon Avatar animated show; it disproves mandatory Japanese origin in that occurrence but does not disambiguate a style-shaped work from any animated work. No transfer from Japan-only, style, or proper-name scopes.',
    source_urls=['https://tech.yahoo.com/gaming/articles/avatar-legends-fighting-game-excited-160000457.html',
                 'https://www.paramountpressexpress.com/nickelodeon/shows/avatar-the-last-airbender/releases/?view=104600-nickelodeon-establishes-avatar-studios-brand-new-content-division-devoted-to-expanding-the-world-of-avatar-last-airbender-and-the-legend-of-korra',
                 'https://www.awn.com/animationworld/its-elementary-avatar-last-airbender'])
(a.output/'held-anime.jsonl').write_bytes(enc([anime]))
(a.output/'remaining-receipt.json').write_bytes(enc([dict(after,source_input_pins=pins,linked_existing_models=477,distinct_etymons=28,protected_changes=False,frequency_changed=False,ranking_changed=False)]))
