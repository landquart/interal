#!/usr/bin/env python3
"""Verify the explicit owner positive/negative model examples against the current SQLite."""
import argparse,json,sqlite3
from pathlib import Path
from reconcile_national_formation import canon,digest,require
PAIRS={
 'et11:membership:3462':'stage643:model:da:ru:documented-postroot:traditio',
 'et11:membership:3463':'stage643:model:da:ru:documented-postroot:extradition',
 'et11:membership:3406':'stage643:model:da:en:latin-pivot:traditio',
 'stage64:confirmed-membership:ff87410ce3918c70662b1f25e02db52b5558e2fbfdcce08a1fd9ca851715a950':'stage643:model:da:en:french-pivot:extradition',
 'et11:membership:9153':'stage643:model:pon:de:latin-pivot:componens',
 'et11:membership:9222':'stage643:model:pon:ru:latin-pivot:componens',
 'et11:membership:9223':'stage643:model:pon:ru:latin-pivot:compositio',
}
def run(p,l):
 c=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 for s,n in PAIRS.items():
  require(c.execute('select model_id from binding where membership_id=?',(s,)).fetchall()==[(n,)],'explicit approved exact model changed')
 for t in ('stage643_model_rank','stage643_working_rank'):
  z,=c.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(PAIRS['et11:membership:9153'],t)).fetchall()
  require(any(x[1]=='Hauptkomponente\tnoun' for x in json.loads(z[0])['recorded_competitors']),'later typed compound not in same explicit owner model')
 return dict(lane=l,database_sha256=digest(p),authoritative_DA_models_separate=True,Komponente_Hauptkomponente_one_model=True,component_composition_separate=True,
   no_rank_certificate_or_membership_admission_implied=True)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('index',type=Path);p.add_argument('lane');z=p.parse_args();print(canon(run(z.index,z.lane)))
