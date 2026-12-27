"""Generate review frames for the supplementary 2nd ES file and 192 additional FR blocks. Uses same sample seed as R32."""
from pathlib import Path
p=Path(__file__).parent
a=(p/'r32_frame_es.py').read_text().replace('Part 1 only','Part 2 only').replace('Interal_ES_Clean_1.jsonl.zst','Interal_ES_Clean_2.jsonl.zst').replace('f4f0afb0a0996fabab57ee4109d275f8121deb33022c983922ffedde7d8be728','a6fd4c3db3385b057e4998c0418b092da8eedf867a9fb3ea3cd6124bde049104').replace('r32-es-frame.PRIVATE.json','r35-es-frame-part2.PRIVATE.json')
(p/'r35_es_private.local.py').write_text(a)
b=(p/'r32_frame_fr.py').read_text().replace("if (lo==1408)!=tail:continue","if lo not in (1024,1088,1152):continue").replace("if (lo>=1408)!=tail:continue","if lo not in (1024,1088,1152):continue")
b=b.replace("if bool(lo>=1408)!=tail:continue","if lo not in (1024,1088,1152):continue")
b=b.replace('if not (lo==1408 if tail else lo in (1216,1280,1344)):continue','if lo not in (1024,1088,1152):continue')
assert 'if lo not in (1024,1088,1152)' in b
b=b.replace("('r32-fr-frame-extension.PRIVATE.json' if tail else 'r32-fr-frame.PRIVATE.json')","'r35-fr-frame-extra.PRIVATE.json'")
(p/'r35_fr_private.local.py').write_text(b)
