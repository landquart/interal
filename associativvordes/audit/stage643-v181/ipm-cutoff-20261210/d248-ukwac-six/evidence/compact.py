"""Pack only relevant positive raw and approved spelling loci for ranking replay."""
import argparse,json
from pathlib import Path
p=argparse.ArgumentParser()
for k in ('union','alias','controls','heads','aliasheads','out'):
 p.add_argument('--'+k,type=Path,required=True)
a=p.parse_args()
def load(p):return json.loads(p.read_bytes())
def write(name,o):(a.out/name).write_text(json.dumps(o,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
who={'ascribable','veritably','gratuitousness','laboriousness','habitability','malevolently','habability','hababilities','labouriousness','habitabilities','labouriousnesses'}
u,v=load(a.union),load(a.alias)
assert all(u[k]==v[k] for k in ('raw_rows','raw_total','inferred_denominator','approved_rows','controls'))
o={k:u[k] for k in ('raw_rows','raw_total','inferred_denominator')}
o.update(source_asset_sha='d12817a97bda218a49fa20bb19e3129cd29539c0c6dc6c4bfb2ee2408f4ed3c4',source_body_sha='fa45cebf40b75b060d33e64f88cbbc397ae494bb72b621b9b3fe3b3895ce90eb',targets={k:r for k,r in (u['targets']|v['targets']).items() if k in who})
assert len(o['targets'])==8
write('target-source.json',o)
by={}
for row in load(a.heads)+load(a.aliasheads):
 if row['word'] not in who:continue
 if row['line'] in by:
  old=by[row['line']]
  assert all(old[k]==row[k] for k in ('word','pos','raw_sha','forms','senses'))
  for x in row['incoming']:
   if x not in old['incoming']:old['incoming'].append(x)
 else:by[row['line']]=row
write('target-heads.json',[by[j] for j in sorted(by)])
c=load(a.controls)['diagnostics']
write('controls.json',{'all_133124_orthographic_transform_upper':c['trans'],
 'ascii_upper_independent':{k:c['ascii_edge'][k] for k in ('full_exact_matches','approved_larger','approved_smaller')},
 'write_count':0})
