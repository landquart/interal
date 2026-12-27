"""Small reproducible lookup of additional complete source nouns/verbs from the four available official auxiliary lexicons. Never award an auxiliary vote or publish the full lexical data."""
import json,zipfile,sqlite3,sys,pathlib,collections,hashlib
from r21_index_review import calc_form as P
from r21_screen_work import values,L,norm,F
H=pathlib.Path(__file__).parent
db,arc,out=sys.argv[1:];c=sqlite3.connect(db);tg={v[0] for v in c.execute("select distinct target_synset from current_candidate_source_disposition where latest_disposition='individual_source_sense_review_outstanding'")};z=zipfile.ZipFile(arc)
sources={l:next(n for n in z.namelist() if n.endswith('wn-data-'+l+'.tab')) for l in ('cat','pol','ron','swe')};aux=collections.defaultdict(list)
for l,path in sources.items():
 for raw in z.open(path):
  vals=raw.decode().strip('\r\n').split('\t')
  if len(vals)!=3 or vals[0] not in tg or not vals[1].endswith(':lemma'):continue
  t,_,w=vals
  if len(w)<=32 and not any(ch in w for ch in ' _/'):aux[t].append((l,w))
counts={};new=[]
for t in sorted(tg):
 ws={l:[w for w in values(t,l) if not any(ch in w for ch in ' _/')] for l in L};old={norm(w) for arr in ws.values() for w in arr};cand={}
 for l,w in aux[t]:
  f=norm(w)
  if not f or f in old:continue
  cand.setdefault(f,[]).append((l,w))
 for f,origin in sorted(cand.items()):
  score={}
  for l,words in ws.items():
   passed=[]
   for w in words:
    v=P(f,w)
    if v['passed']:passed.append((v['D'],w))
   if passed:score[l]=min(passed)[1]
  if len(score)>=4:new.append({'target':t,'test':f,'aux':origin,'original_national_form_max':len(score),'control_matches':score})
 counts[t]=len(cand)
result={'open_senses':len(tg),'files':sources,'compound_candidates_excluded':True,'four_auxiliary_only_counts':counts,'max4or5':new};pathlib.Path(out).write_text(json.dumps(result,ensure_ascii=False,sort_keys=True));print('targets',len(tg),'full_aux_forms',sum(counts.values()),'5+',[(v['target'],v['test'],v['original_national_form_max']) for v in new if v['original_national_form_max']>=5]);print('4',[(v['target'],v['test']) for v in new if v['original_national_form_max']==4])
