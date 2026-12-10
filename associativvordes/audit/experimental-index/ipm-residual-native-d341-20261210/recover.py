#!/usr/bin/env python3
"""D341: upper envelopes for documented compound spellings / inflections.
Count all potentially relevant surface tokens (not lexical-family assignments).
Never equate a component with the whole expression or infer a zero from an
incomplete lexical dictionary. All changes remain experimental."""
import argparse,collections as C,csv,decimal,gzip,io,json,lzma,sqlite3,sys,tarfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'ipm-residual-native-d340-20261210'))
import recover as prev
rp=prev.rp;D=prev.D;J=prev.J;need=prev.need;sha=prev.sha
BASE='df5dab0cf966d44c024095c40d26eea8d71bd1d80ac72cf1d2da7f7291e1b123'
MAN=prev.MAN
PARENT='9deeac45bf2a0dbae1550de40463e8eb1b2458b1e9805982e4c88f21c5a4e299'
REV='d341-documented-compound-surface-envelope';LEDGER='stage643_ipm_compound_surface_d341'
# Mandatory written components of the recorded expression, including the
# documented inflectional variants. Substring hits include unrelated tokens
# by design; they cannot be taken as membership, lower bounds or point IPM.
RULES={
 ('en','black-a-vised'):(['black','blak'],'https://dsl.ac.uk/entry/snd00062981'),
 ('en','alter ego'):(['ego'],'https://dictionary.cambridge.org/dictionary/english/alter-ego'),
 ('es','cuerpo fructífero'):(['fructifer'],'https://dle.rae.es/fruct%C3%ADfero'),
 ('fr','fac-similé'):(['simil'],'https://www.dictionnaire-academie.fr/article/A9F0046'),
 ('fr',"s'abstenir"):(['abst'],'https://www.dictionnaire-academie.fr/conjuguer/A9A0178'),
 ('fr','auto-immun'):(['immun'],'https://dictionnaire-academie.fr/article/A9_0040'),
 ('fr','gastro-entérologie'):(['enterolog'],'https://www.larousse.fr/dictionnaires/francais/gastro-ent%C3%A9rologie/36230'),
 ('fr','gastro-intestinal'):(['intestin'],'https://www.cnrtl.fr/definition/gastro-intestinal'),
 ('fr','micro-organisme'):(['organism'],'https://www.cnrtl.fr/definition/micro-organisme'),
 ('it','nave-faro'):(['far'],'https://www.treccani.it/vocabolario/faro/'),
 ('it','Stato-nazione'):(['nazion'],'https://www.treccani.it/enciclopedia/stato-nazione/'),
 ('ru','альтер эго'):(['эго'],'https://gramota.ru/poisk?query=%D0%B0%D0%BB%D1%8C%D1%82%D0%B5%D1%80%20%D1%8D%D0%B3%D0%BE')
}
# This is a fixed written-form envelope, not a claim that the historical
# spelling list contains every imaginable variant.
LEX=rp.LEXIK
SIMPLE={
 'transvestite':['transvestite','transvestites'],
 'pulmonologie':['pulmonologie','pulmonologies'],
 'adrénalectomie':['adrénalectomie','adrénalectomies'],
 'plurinationalité':['plurinationalité','plurinationalités'],
 'préterintentionnel':['préterintentionnel','préterintentionnels','préterintentionnelle','préterintentionnelles']
}
def main(a):
 parent=json.loads(a.parent.read_text());m=json.loads(a.manifest.read_text())
 need(parent['checkpoint']=='D340' and parent['logical_sha256']==PARENT and sha(a.base)==BASE and sha(a.manifest)==MAN,'D340 parent lock')
 a.out.mkdir(parents=True,exist_ok=False)
 with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  rows=list(db.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source where ipm_upper is null order by source_id,lexeme_id'))
  need(len(rows)==765,'residual census')
  jobs=C.defaultdict(list)
  for i,s,l,w,lo,hi,pt,st,ev in rows:
   if (l,w) in RULES and (('/hermit_' in s) or s in (rp.SLR,rp.BNC,rp.COR,rp.LIF,LEX)):
    jobs[s].append((i,l,w))
   if s==LEX and w in SIMPLE:jobs[s].append((i,l,w))
  hits=C.defaultdict(list);reports={}
  for s,js in jobs.items():
   if s==LEX:continue
   if s in (rp.COR,rp.LIF):
    keys={'fructifero','fructifera','fructiferos','fructiferas'}
    raw=rp.raw_member(a.artifacts,m[s])
    if s==rp.COR:
     heads,parents,frows,invalid,info=rp.corpes(raw,keys)
     ids=set().union(*(parents.get(k,set()) for k in keys))
     if ids&invalid:continue
     rr=[heads[i] for i in sorted(ids)];den=184108153
    else:
     f,info=rp.lifcach(raw,keys);rr=sorted({r[0]:r for k in keys for r in f.get(k,[])}.values());den=451339902
    for i,l,w in js:hits[i,s]=[dict(rows=rr,count=sum(r[4] if s==rp.COR else r[3] for r in rr),den=den,mode='publisher_annotated_component_envelope',census=info)]
    continue
   raw=None;den=m[s]['normalization_denominator']
   if s==rp.BNC:
    if not a.bnc.is_file():continue
    need(sha(a.bnc)==rp.BNC_DOC,'BNC original document list lock')
    def it():
     with lzma.open(a.bnc,'rt',encoding='utf8') as f:
      for line in f:
       w,n,d=line.split();yield w,int(n)
    iterator=it()
   else:
    raw=rp.raw_member(a.artifacts,m[s])
    if s==rp.SLR:
     with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:obj=json.load(t.extractfile('es_wordlist.json'))
     iterator=obj.items()
    else:iterator=(line.strip().rsplit(maxsplit=1) for line in raw.decode('utf8').splitlines() if line.strip())
   patterns={w:RULES[l,w][0] for i,l,w in js};counts=C.defaultdict(C.Counter);mass=nrow=0
   for w,n in iterator:
    n=int(n);nrow+=1;mass+=n;k=rp.key(w)
    for name,p in patterns.items():
     if any(q in k for q in p):counts[name][w]+=n
   if s==rp.BNC:need((nrow,mass)==(13183627,104778375),'BNC full census')
   if s==rp.SLR:need((nrow,mass)==(2976458,1030901626),'SLR full census')
   if s==rp.RUS:need(nrow==1423050,'Russian subtitle census')
   reports[s]=dict(rows=nrow,raw_mass=mass,denominator=den,original_sha256=m[s]['sha256'])
   for i,l,w in js:
    rr=sorted(counts[w].items());hits[i,s]=[dict(rows=rr,count=sum(n for _,n in rr),den=den,mode='full_native_surface_necessary_written_component',census=reports[s])]
  # Exact same publisher release, counts for classified and unclassified
  # graphies. A missing graphy is NOT a zero when the head itself is absent.
  # For the pronominal lexeme inspect the separate multimots table.
  need(sha(a.forms)==prev.FORMS and sha(a.documentation)==prev.DOC,'LeXiK release lock')
  fdict=C.defaultdict(set);frows=C.defaultdict(list);multi=[]
  for file in (a.forms,a.unclassified):
   with gzip.open(file,'rt',encoding='utf-8-sig',newline='') as f:
    for j,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
     k=prev.nfc(r['ortho'])
     if k in {prev.nfc(x) for ff in SIMPLE.values() for x in ff}:
      fdict[k].add(r['freq_wikipedia']);frows[k].append(dict(file=file.name,line=j,ortho=r['ortho'],lemma=r.get('lemme'),freq=r['freq_wikipedia']))
  with gzip.open(a.multimots,'rt',encoding='utf-8-sig',newline='') as f:
   for j,r in enumerate(csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE),2):
    if prev.nfc(r['ortho']).replace('’',"'")=="s'abstenir":multi.append(dict(line=j,ortho=r['ortho'],freq=r['freq_wikipedia'],composition=r.get('composition')))
  reports[LEX]=dict(forms_sha256=sha(a.forms),unclassified_sha256=sha(a.unclassified),multimots_sha256=sha(a.multimots),documentation_sha256=sha(a.documentation),multimots_matches=multi)
  patch={};diagnostics=[]
  for i,s,l,w,lo,hi,pt,st,ev in rows:
   p=None;cap=None
   scope=prev.exact_row_scope(db,i,l,w)
   if lo==0 and pt is None and not json.loads(ev).get('conflicts') and scope:
    if hits.get((i,s)):
     h=hits[i,s][0];cap=prev.cap_count(h['count'],h['den'])
     # Store compact evidence with all contributing rows in deterministic
     # order. A cap applies only to the recorded lexical form envelope.
     p=dict(kind=h['mode'],source_observation=h,dictionary=RULES[l,w][1],mandatory_written_components=RULES[l,w][0],all_matches_counted_even_if_unrelated=True)
    elif s==LEX and w in SIMPLE:
     ff=SIMPLE[w];ks=[prev.nfc(x) for x in ff]
     if all(len(fdict[k])==1 and next(iter(fdict[k])) for k in ks):
      cap=prev.cap_graphies([next(iter(fdict[k])) for k in ks]);p=dict(kind='publisher_all_documented_graphies_measured',forms=ff,rows=[r for k in ks for r in frows[k]],publisher_documentation=prev.LEXIK_DOC)
    elif s==LEX and w=="s'abstenir" and multi:
     vs={x['freq'] for x in multi}
     if len(vs)==1 and next(iter(vs)):
      # This publisher's phrase frequency is sampled, not a certified
      # full-corpus upper bound; retain observation without applying.
      pass
   if p is not None:
    p.update(scope_identity=scope,source_native_recorded_scope_only=True,actual_lexical_IPM_certified=False,sense_IPM_certified=False,aggregate_upper_only=True,conditional_on_recorded_orthographic_inventory=True)
    patch[i,s]=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st],new=[lo,cap,None],state=REV,revision=REV,approved_sha256=m[s]['adapted_sha256'],original_sha256=m[s]['sha256'],proof=p)
   if s in jobs and any(x[0]==i for x in jobs[s]):
    diagnostics.append(dict(lexeme=i,source=s,language=l,word=w,changed=p is not None,new_interval=[lo,cap] if p else None,observations=reports.get(s),graphies={k:sorted(fdict[k]) for k in [prev.nfc(x) for x in SIMPLE.get(w,[])]} if s==LEX else None))
 need(patch,'new correction required')
 f=a.out/'bounds.jsonl.gz';prev.gz(f,[patch[k] for k in sorted(patch)])
 prev.gz(a.out/'compound-review.jsonl.gz',diagnostics)
 audit=dict(base_sha256=BASE,source_manifest_sha256=MAN,correction_sha256=sha(f),corrections=len(patch),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch.values()).items())},reviewed_rows=len(rows),targeted_rows=len(diagnostics),reports=reports,methodology_unchanged=True,source_roster_unchanged=True,global_certified=False,complete=False,production_changed=False)
 ap=a.out/'source-audit.json';prev.write(ap,audit);print(J(audit),flush=True)
 if a.dry_run:return
 def ac(x,m0,mp):need(x==audit and m0==m and sha(mp)==MAN,'audit lock')
 def rc(z,r,cfg,m0,au,db):
  need(J(z)==J(patch[z['lexeme'],z['source']]) and list(r[:4])==z['prior'] and r[4:6]==(z['language'],z['word']),'prior lock')
  need(cfg[z['source']]['sha256']==z['approved_sha256'] and prev.exact_row_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'scope and source lock')
 dst=a.out/'D341.sqlite'
 rr=prev.apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',policy=dict(base=BASE,ledger=LEDGER,revision=REV,audit=ac,row=rc))
 need(rr['unknown_upper']==765-len(patch) and rr['corrected_pairs']==len(patch) and rr['source_points']==6673 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
 with sqlite3.connect(dst.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
  rem=[dict(language=l,source=s,unknown=n) for l,s,n in db.execute('select language,source_id,count(*) from ipm_lexeme_source where ipm_upper is null group by language,source_id order by language,source_id')]
 need(sum(z['unknown'] for z in rem)==rr['unknown_upper'],'residual census')
 prev.write(a.out/'parent.json',dict(checkpoint='D341',physical_sha256=sha(dst),logical_sha256=rr['logical_delta_sha256'],parent_logical_sha256=PARENT,source_pairs=56650,lexemes=14440,source_interval_updates=len(patch),experimental_unknown_upper=rr['unknown_upper'],previous_experimental_unknown_upper=765,remaining=rem,experimental_only=True,actual_lexical_IPM_recovery_complete=False,methodology_unchanged=True,source_roster_unchanged=True,production_changed=False,global_certified=False,complete=False,integrity_check='ok',foreign_key_check='ok'))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('base','parent','manifest','artifacts','bnc','forms','unclassified','multimots','documentation','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--dry-run',action='store_true');main(p.parse_args())
