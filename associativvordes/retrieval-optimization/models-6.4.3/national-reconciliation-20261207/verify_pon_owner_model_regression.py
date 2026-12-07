#!/usr/bin/env python3
"""Verify owner PON exact model rules without altering admissions or frequency."""
import argparse,gzip,json
from pathlib import Path
from reconcile_national_formation import canon,digest,require
EXPECTED={
 'Komponente':('et11:membership:9153','stage643:model:pon:de:latin-pivot:componens'),
 'Komponist':('et11:membership:9162','stage643:model:pon:de:german-pivot:komponist'),
 'компонент':('et11:membership:9222','stage643:model:pon:ru:latin-pivot:componens'),
 'композиция':('et11:membership:9223','stage643:model:pon:ru:latin-pivot:compositio'),
}
REFS={
 'Hauptkomponente\tnoun':EXPECTED['Komponente'][1],
 'Komponistin\tnoun':EXPECTED['Komponist'][1],
}
def scope(n,v):
 out={}
 for l in ('less','cond'):
  p=n/f'active-handoff-v{v}'/l
  meta=json.loads((p/f'{l}-receipt.json').read_text())
  pins={x['file']:x['sha256']for x in meta['outputs']}
  def read(tag):
   f=p/f'{l}-{tag}.jsonl.gz'
   require(digest(f)==pins[f.name], 'exact owner guard input mismatch')
   return map(json.loads,gzip.open(f,'rb'))
  active={};counts={}
  for a in read('approved-lexeme-frequency-intervals'):
   w=a['word']
   if w not in EXPECTED:continue
   sc,m=EXPECTED[w]
   for b in a['live_scopes']:
    if b['scope']==sc:
     require(b['model']==m and w not in active,'explicit owner-associated scope separated or duplicated')
     active[w]=dict(scope=sc,model=m,unchanged_F=a['F'])
  require(set(active)==set(EXPECTED),'missing exact required PON scope')
  for a in read('exact-recorded-competition'):
   if a['family']!='et11:family:pon':continue
   ref=a['ref']
   if ref in REFS:
    require(a['model']==REFS[ref] and a['kind']=='external' and a['admissibility_not_inferred'] and ref not in counts,
      'later exact comparator migrated to a wrong target or became an admission')
    counts[ref]=dict(model=a['model'],old_upper_F=a['old_F_upper'],current_upper_F=a['current_F_upper'])
  require(set(counts)==set(REFS),'exact approved comparator identity not found')
  out[l]=dict(pinned_sqlite_sha256=meta['database_sha256'],exact_memberships=active,matched_only_typed_external_candidates=counts,
    explicit_no_active_model_conflation=True,coverage_or_global_leader_not_inferred=True)
 return dict(version=v,argument='Hauptkomponente is a later compound of Komponente; Russian component and composition have distinct first lexical formations.',lanes=out)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--version',type=int,required=True)
 z=p.parse_args();z.out.write_text(canon(scope(z.root,z.version))+'\n')
