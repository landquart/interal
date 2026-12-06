"""Nonbinding sensitivity for the Italian descendants of disputed Latin hereditare."""
import json,sys,sys
from pathlib import Path
from recover import DB,F,C,I
repo=Path(sys.argv[1])
sys.path[:0]=[str(repo),str(repo.parent)]
from automatic_frequency import p_bounds, top_five_bounds
baseline=Path(sys.argv[2])
db=DB(baseline/'index.sqlite')
family='et11:family:hered'
documented=[n for n, in db.execute("select distinct m.lexeme_id from membership m join binding b on m.id=b.membership_id where m.family=? and m.language='it' ", (family,))]
open_ids=[I(5313),I(5316)]
assert not db.execute("select 1 from binding where membership_id in (?,?)",open_ids).fetchone()
for a in open_ids:
 assert db.execute('select 1 from residual where id=? and protected=1',(a,)).fetchone() is None
new=['et11:lexeme:5313','et11:lexeme:5316']
raw={}
for i in [*documented,*new]:
 w,lo,hi,p=db.execute('select word,F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone()
 assert 0<=lo<=hi<=100
 raw[i]={'lexeme':i,'word':w,'F':[lo,hi],'typed':bool(json.loads(p)['typed_frequency'])}
def model(xs):
 score=(max((raw[i]['F'][0] for i in xs if raw[i]['typed']),default=0),max(raw[i]['F'][1] for i in xs))
 dominant=sorted(i for i in xs if raw[i]['typed'] and all(i==j or raw[i]['F'][0]>raw[j]['F'][1] for j in xs))
 unknown=[i for i in xs if raw[i]['F'][1]>=score[0]]
 return {'F':score,'P':p_bounds(score,(0,100)),'A':[0,100],'finite_dominant_representatives':dominant,'candidate_lexemes':sorted(unknown),'globally_certified':False}
cases={}
for k,mapping in [
 ('baseline_only_documented',{'hereditas':documented}),
 ('direct_heres_to_hereditare',{'hereditas':documented,'hereditare':new}),
 ('ThLL_heres_via_hereditas_to_hereditare',{'hereditas':documented+new})]:
 by={m:model(xs) for m,xs in mapping.items()}
 cases[k]={'models':by,'finite_top_five_of_those_models_only':top_five_bounds({m:x['P'] for m,x in by.items()})}
p={'index_sha256':F(baseline/'index.sqlite'),'family':family,'language':'it','scope_ids':open_ids,'hypothetical_only':True,'assignments_applied':0,
 'membership_changes':0,'profile_changes':0,'source_evidence_both_readings':True,'profiles':raw,'cases':cases,
 'comparison_summary':'Model partitions differ and possible representative identities change; no finite leader in any tested branch, untyped frequencies and uncertified top five for full index.'}
Path(sys.argv[3]).write_text(C(p)+'\n')
print(F(Path(sys.argv[3])),C(cases))
