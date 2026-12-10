"""Reconcile four BNC and one HeRMIT Russian source envelope from actual source positives."""
import argparse,collections,gzip,json,sys,sqlite3
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
POOL=rank.POOL
OLD='stage643_de_exact_typed_priority_d238'
LEDGER='stage643_en_bnc_alias_envelopes_d239'
REV='d239-bnc-hermit-verified-spelling-and-abbreviation-envelopes'
RU='ru/hermit_2018_ru_full_lemmatized_pymorphy3_ipm6.json'
PARENT='49c1c02284f792ba86f27efd507d72244f8877748fb34335353f537ed65e4825'
SRC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def load(p):return json.loads(p.read_bytes())
def run(a):
 par=load(a.parent);proof=load(a.proof); pins=load(a.lock)
 need(par['physical_sha256']==sha(a.base) and par['logical_sha256']==PARENT,'D238 physical and logical input pins')
 need(sha(a.proof)==pins['sha256'] and not proof['rank_claimed'] and not proof['DB_writes'],'exact read-only BNC source proof')
 need(sha(a.manifest)=='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074','frozen source manifest')
 ru_raw=gzip.decompress(a.ru.read_bytes());need(sha(a.ru)==pins['ru_gzip_sha256'] and __import__('hashlib').sha256(ru_raw).hexdigest()==pins['ru_sha256'],'RU reproducible source proof')
 ru=json.loads(ru_raw);need(ru['database_writes']==0 and ru['new_rank_certifications']==0,'RU exact source scope')
 m=load(a.manifest)
 with ro(a.base) as c:
  need(logical_hash(c,set(par['updates'])|{OLD})==PARENT,'D238 logical dataset')
  need({x['word'] for x in proof['rows']}=={'clamor','demented','pluperfect','segmentally'} and len(proof['rows'])==4,'exact admitted candidates')
  out=[]
  for z in proof['rows']:
   i=z['lexeme_id'];s=z['source']
   row=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,s)).fetchone()
   need(row and row[:3]==(0.,None,None) and row[4:6]==('en',z['word']) and not json.loads(row[-1])['conflicts'],'exact unbounded approved source row')
   need(s==SRC and z['source_before'][s]==[0,None] and not z['sense_IPM_certified'] and z['positive_exact_count']>0 and z['lexical_point_IPM'] is None,'positive whole lexical qualifier')
   need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(s,)).fetchone()[0]==proof['pins']['approved']==m[s]['adapted_sha256'],'BNC approved source pin')
   out.append(dict(lexeme=i,source=s,language='en',word=z['word'],new=[0.,float(z['IPM'][1]),None],prior=list(row[:4]),
     approved_sha256=proof['pins']['approved'],original_sha256=proof['pins']['native'],proof=z,state=REV,revision=REV))
  z,=ru['candidate_rows_proposed']
  i=z['lexeme'];w=z['head']
  row=c.execute('SELECT ipm_lower,ipm_upper,lexical_point_ipm,state,language,word,evidence FROM ipm_lexeme_source WHERE lexeme_id=? AND source_id=?',(i,RU)).fetchone()
  need(row and row[:3]==(0.,None,None) and row[4:6]==('ru',w) and w=='текстовой' and not json.loads(row[-1])['conflicts'],'RU exact unbounded canonical row')
  need(z['old_IPM']==[0,None] and z['positive_original_forms']==145 and z['never_treat_as_sense_frequency'] and not z['changes_current_rank_decision'],'RU strict native positive lexical gate')
  need(c.execute('SELECT sha256 FROM ipm_source WHERE id=?',(RU,)).fetchone()[0]==ru['pins']['approved']==m[RU]['adapted_sha256'],'HeRMIT approved source pin')
  out.append(dict(lexeme=i,source=RU,language='ru',word=w,new=[0.,float(z['proposed_IPM'][1]),None],prior=list(row[:4]),
    approved_sha256=ru['pins']['approved'],original_sha256=ru['pins']['original'],proof=z,state=REV,revision=REV))
  before=c.execute('SELECT count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL').fetchone()[0]
 expected={(z['lexeme'],z['source']):z for z in out}
 a.out.mkdir(parents=True,exist_ok=False)
 patch=a.out/'bounds.jsonl.gz'
 with patch.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as f:
  for k,x in sorted(expected.items()):f.write((J(x)+'\n').encode())
 audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(patch),corrections=5,sources={SRC:dict(changed=4),RU:dict(changed=1)},complete=False)
 ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n')
 def auditcheck(x,ma,_):need(x==audit and ma==m,'signed audit preimage')
 def rowcheck(x,r,cfg,ma,au,db):need(x==expected[x['lexeme'],x['source']] and list(r[:4])==x['prior'],'exact prior replay')
 dst=a.out/'D239.sqlite'
 first=apply(a.base,patch,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=auditcheck,row=rowcheck))
 need(first['unknown_upper']==before-5 and first['source_points']==12417 and first['legacy_F_recomputed_without_source_changes']==0,'only five source uppers resolve')
 rank.LEDGER=LEDGER
 counts,mirror,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{x['lexeme'] for x in out})
 need(all(counts[t]['scoped_winner_total']==par['scoped_winner_totals'][t] for t in RANKS),'no representative change from these envelopes')
 res=dict(physical_sha256=sha(dst),logical_sha256=digest,scoped_winner_totals=par['scoped_winner_totals'],scoped_national_winner_totals=par['scoped_national_winner_totals'],
   source_interval_updates=5,unknown_before=before,unknown_after=first['unknown_upper'],rank_status=counts,legacy_mirrors_skipped=legacy,exact_model_metadata_updates=mirror,
   proof_sha256=sha(a.proof),ru_proof_sha256=pins['ru_sha256'],integrity_check='ok',foreign_key_check='ok',global_certified=False,complete=False,production_changed=False,membership_changes=0)
 for n in ('parent.json','integration-receipt.json'):(a.out/n).write_text(J(res)+'\n')
 print(J(res))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','proof','ru','lock','manifest','out'):p.add_argument('--'+k,type=Path,required=True)
 run(p.parse_args())
