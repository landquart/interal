#!/usr/bin/env python3
"""Reconcile original tagged corpora; exact archived POS, no sense allocation."""
import argparse,base64,collections,csv,decimal,gzip,hashlib,itertools,json,lzma,os,sqlite3,tempfile,unicodedata,zipfile
from pathlib import Path
from full_scan import canon,recalc,meet,sha,gzwrite
from resolve_head_ipm import require,rank_update,TABLES,PINS,POS
from complete_heads import key,TARGET
D=decimal.Decimal; Q=D('.000001')
PIN='64ab27cb497a75a2af3b791d1544b9b6dca1a691bb38b80304525d2e2493e4f3'
SOURCES={
 'fr/lexique383.livres.lemma.cleaned_ipm6.json':dict(file='Lexique383.tsv',raw_sha='637ba37a767a66679c48371d673ece50cbf541b49a4e40e598963d4f3fbce52b',mode='book',tags=dict(noun='NOM',verb='VER',adj='ADJ',adv='ADV')),
 'fr/lexik.wikipedia.lemma.cleaned_ipm6.json':dict(file='lexik_lemmes.tsv.gz',raw_sha='a4ed2ad413883f1adc116fd99cabc1dc64568deed8e096247dbe749d6e819c23',mode='wiki',tags=dict(noun='NOUN',verb='VERB',adj='ADJ',adv='ADV')),
 'ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json':dict(file='rnc.tsv.xz',raw_sha='5bcafa223f79ed0b7b9547208f2ca6c07fe9a7abe4d5c3dbaad4f76210176827',mode='count',den=64241339,tags=dict(noun='s',verb='v',adj='a',adv='a')),
 'ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json':dict(file='ruwac.tsv.xz',raw_sha='200dbeafc12475392cd45f372e487865743cc6ab1fe0874c36b2afb67ab2a3f6',mode='count',den=1464816263,tags=dict(noun='n',verb='v',adj='a',adv='r'),allowed='navmprsciq')}
def gloss(s):return unicodedata.normalize('NFC',str(s)).strip()
def records(folder):
 out=collections.defaultdict(list);seen=set()
 for p in sorted(folder.glob('*.zip')):
  with zipfile.ZipFile(p) as z:
   r=json.loads(z.read('receipt.json'));ed=r['edition'];pin=r['source_sha256'];require(ed not in seen and pin==PINS[ed] and r['target_sha256']==TARGET and r['prior_pin_match'],'dictionary lock');seen.add(ed)
   raw=gzip.decompress(z.read('records.jsonl.gz'));require(hashlib.sha256(raw).hexdigest()==r['record_output_sha256'],'record lock')
   for b in raw.splitlines():
    x=json.loads(b);l=x['language'];w=x['word']
    if not x['normalized_direct'] or l not in ('fr','ru'):continue
    b=base64.b64decode(x['raw_base64'],validate=True);require(hashlib.sha256(b).hexdigest()==x['raw_sha256'],'raw hash');v=json.loads(b);require((v['lang_code'],v['word'])==(l,w),'head identity')
    senses=[]
    for i,s in enumerate(v.get('senses',[])):
     senses.append(dict(slot=i,glosses=sorted(set(map(gloss,s.get('glosses',[])+s.get('raw_glosses',[])))),alt=bool(s.get('alt_of') or s.get('form_of') or set(s.get('tags',[]))&{'form-of','alt-of'})))
    out[l,key(w)].append(dict(edition=ed,word=w,pos=v.get('pos'),raw_sha256=x['raw_sha256'],source_sha256=pin,line=x['line'],senses=senses,etymology_number=v.get('etymology_number'),etymology_present=bool(v.get('etymology_text') or v.get('etymology_texts')),alias=bool(set(v.get('tags',[]))&{'form-of','alt-of'})))
 require(seen==set(PINS),'missing dictionary edition');return out

def scope_pos(p,rs):
 w=p.get('word');g=gloss(p.get('gloss',''));s=p.get('source');s=s if isinstance(s,dict) else {};selected=collections.defaultdict(set);aligned=s.get('reading_alignment') or {}
 if isinstance(aligned,dict):
  for x in aligned.get('source_slots',[]):
   if isinstance(x,dict):selected[x.get('raw_sha256')].update(k for k in x.get('slots',[]) if type(k) is int)
 if isinstance(s.get('target_evidence'),list):
  for x in s['target_evidence']:
   if isinstance(x,dict):selected[(x.get('article') or {}).get('raw_sha256')].update(k for k in x.get('slots',[]) if type(k) is int)
 d=s.get('dictionary') or {}
 if isinstance(d,dict):selected[d.get('raw_sha256')].update(k for k in s.get('literal_or_reviewed_sense_slots',[]) if type(k) is int)
 found=[x for x in rs if x['word']==w and x['pos'] in POS and not x['alias'] and any(not t['alt'] and (g in t['glosses'] or t['slot'] in selected[x['raw_sha256']] and t['glosses']) for t in x['senses'])]
 ps={x['pos'] for x in found}
 if p.get('pos') in POS:
  if ps and ps!={p['pos']}:return None
  ps={p['pos']}
 if not w or not g or len(ps)!=1:return None
 pos=next(iter(ps));return dict(pos=pos,gloss=p['gloss'],matched_records=sorted({x['raw_sha256'] for x in found}),explicit_POS=p.get('pos')==pos)

def unique_head(rs,w,l,pos,ids):
 xs=[r for r in rs if r['pos']==pos]
 if not ids or not xs or any(r['word']!=w or r['alias'] or not r['senses'] or any(t['alt'] or not t['glosses'] for t in r['senses']) for r in xs):return None
 if len([r for r in xs if r['edition']==l])!=1 or len([r for r in xs if r['edition']=='en'])!=1:return None
 if not any(r['etymology_present'] for r in xs) or not any(r['raw_sha256'] in ids for r in xs):return None
 if any(n>1 for n in collections.Counter(r['edition'] for r in xs).values()):return None
 return xs

def read_raw(cfg,raw,wanted):
 p=raw/cfg['file'];require(sha(p)==cfg['raw_sha'],'original source pin '+p.name);rows=collections.defaultdict(list);n=0
 if cfg['mode'] in ('book','wiki'):
  opener=p.open if cfg['mode']=='book' else lambda **kw:gzip.open(p,'rt',**kw)
  with opener(encoding='utf8',newline='') as f:
   t=csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
   for r in t:
    n+=1;w=r['lemme']
    if w not in wanted:continue
    if cfg['mode']=='book':
     if r['ortho']==w and r['islem']=='1':rows[w].append([t.line_num,r['cgram'],r['freqlemlivres']])
    else:rows[w].append([t.line_num,r['upos'],r['freq_wikipedia'] or '0',r['id_lemme']])
 else:
  with lzma.open(p,'rt',encoding='utf8') as f:
   for n,b in enumerate(f,1):
    k,count,*_=b.rstrip('\r\n').split('\t');w,sep,t=k.rpartition('_')
    if sep and w in wanted:rows[w].append([n,t,int(count)])
 return rows,n

def strata(conf,rows,aggregate):
 if not rows:return None
 v=D(str(aggregate));group=collections.defaultdict(list)
 for r in rows:group[r[1]].append(D(str(r[2])))
 if conf['mode']=='book':
  if any(len(set(xs))!=1 for xs in group.values()):return None
  sums={t:xs[0] for t,xs in group.items()}
 else:sums={t:sum(xs,D(0)) for t,xs in group.items()}
 if conf['mode']=='count':sums={t:x*D(1_000_000)/conf['den'] for t,x in sums.items()}
 if sum(sums.values(),D(0)).quantize(Q,rounding=decimal.ROUND_HALF_UP)!=v:
  if 'allowed' not in conf:return None
  sums={t:x for t,x in sums.items() if t in conf['allowed']}
  if sum(sums.values(),D(0)).quantize(Q,rounding=decimal.ROUND_HALF_UP)!=v:return None
 return sums

def collect(c,folder,raw):
 rec=records(folder);cfg={i:json.loads(p)['lock'] for i,p in c.execute('select id,payload from ipm_source')};lex={i:(l,w,json.loads(p)) for i,l,w,p in c.execute("select id,language,word,payload from ipm_lexeme where language in ('fr','ru')")};ms=collections.defaultdict(list);groups=collections.defaultdict(set);stats=collections.Counter();proof={};heads={}
 for i,l,w,s,p in c.execute("select l.id,l.language,l.word,m.id,m.payload from ipm_lexeme l join membership m on m.lexeme_id=l.id where l.language in ('fr','ru') order by l.id,m.id"):
  ms[i].append((s,json.loads(p)));groups[l,key(w)].add(i)
 for i,(l,w,v) in lex.items():
  groups[l,key(w)].add(i)
  if not ms[i]:continue
  q=[(s,scope_pos(p,rec.get((l,key(w)),[]))) for s,p in ms[i]]
  if any(x is None for _,x in q) or len({x['pos'] for _,x in q})!=1:stats[l+':unresolved_POS']+=1;continue
  proof[i]=q
 for i,q in proof.items():
  l,w,v=lex[i];pos=q[0][1]['pos'];ids=set().union(*(set(x['matched_records']) for _,x in q));h=unique_head(rec[l,key(w)],w,l,pos,ids)
  if h is None:continue
  valid=True
  for j in groups[l,key(w)]-{i}:
   v=proof.get(j)
   if v is None or v[0][1]['pos']==pos and not set().union(*(set(x['matched_records']) for _,x in v))&{x['raw_sha256'] for x in h}:valid=False;break
  if valid:heads[i]=h
 out=collections.defaultdict(list);receipts={}
 for sid,conf in sorted(SOURCES.items()):
  l=cfg[sid]['language'];wanted={lex[i][1] for i in proof if lex[i][0]==l};rows,n=read_raw(conf,raw,wanted);receipts[sid]=dict(raw_sha256=conf['raw_sha'],raw_rows=n,approved_sha256=cfg[sid]['sha256'],targets=len(wanted))
  for i,q in sorted(proof.items()):
   lang,w,v=lex[i]
   if lang!=l:continue
   lo,hi,pt,o=c.execute('select a.ipm_lower,a.ipm_upper,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) where a.lexeme_id=? and a.source_id=?',(i,sid)).fetchone();o=json.loads(o)
   if pt is not None or len(o['exact_rows'])!=1 or o['variant_rows'] or o['observed_exact_spelling_IPM'] is None:continue
   require(o['source_sha256']==cfg[sid]['sha256'],'approved row lock');st=strata(conf,rows[w],o['observed_exact_spelling_IPM']);tag=conf['tags'][q[0][1]['pos']]
   if not st or st.get(tag,D(0))<=0:stats[sid+':not_reconciled_or_no_positive_POS']+=1;continue
   amount=st[tag];upper=float(amount.quantize(Q,rounding=decimal.ROUND_CEILING));point=float(amount.quantize(Q,rounding=decimal.ROUND_HALF_UP));unique=i in heads and list(conf['tags'].values()).count(tag)==1
   z=[point,point] if unique else [lo,upper]
   if z[0]<lo or z[1]<lo or hi is not None and z[1]>hi:stats[sid+':held_prior_conflict']+=1;continue
   if z==[lo,hi]:continue
   out[i].append(dict(lexeme=i,language=l,word=w,source=sid,source_sha256=cfg[sid]['sha256'],raw_sha256=conf['raw_sha'],raw_rows=rows[w],raw_strata={k:str(v) for k,v in sorted(st.items())},raw_tag=tag,prior_IPM=[lo,hi],IPM=z,lexical_point=unique,scope_proofs=q,unique_POS_dictionary_head=heads.get(i,[]) if unique else [],scope='reconciled_original_POS_lexical_head_aggregate' if unique else 'reconciled_original_POS_upper_only',sense_IPM_certified=False,original_token_level_POS_certified=False,evidence_id=f'stage643-original-POS:{i}:{sid}'))
  print('verified original corpus',sid,n,flush=True)
 return out,stats,receipts

def run(base,folder,raw,out):
 require(sha(base)==PIN,'input lock');require(not out.exists(),'output exists')
 with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
  d=Path(tmp)/'result';d.mkdir();a=sqlite3.connect(base.resolve().as_uri()+'?mode=ro',uri=True);c=sqlite3.connect(d/'index.sqlite');a.backup(c);c.execute('pragma foreign_keys=on');p,stats,receipts=collect(a,folder,raw);cfg={i:json.loads(x)['lock'] for i,x in a.execute('select id,payload from ipm_source')};proofs=[];held=[]
  c.execute('create table stage643_original_POS_update(lexeme_id text,source_id text,payload text not null,primary key(lexeme_id,source_id),foreign key(lexeme_id,source_id) references ipm_lexeme_source(lexeme_id,source_id)) without rowid')
  for i,rs in sorted(p.items()):
   l,w,lo,hi,p0=a.execute('select language,word,F_lower,F_upper,payload from ipm_lexeme where id=?',(i,)).fetchone();v=json.loads(p0);ipm=dict(v['IPM']);typed=v['typed_frequency']
   if v.get('conflicts'):held.append({'lexeme':i,'reason':'prior conflict'});continue
   try:
    for x in rs:ipm[x['source']]=meet(ipm[x['source']],x['IPM'])
    f,cats=recalc({s:cfg[s] for s in ipm},ipm);final=meet(f,[lo,hi])
    for _,iv in v.get('legacy_F_constraints',[]):final=meet(final,iv)
   except ValueError as exc:held.append({'lexeme':i,'reason':str(exc)});continue
   for x in rs:
    s=x['source'];iv=ipm[s];e=json.loads(c.execute('select evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,s)).fetchone()[0]);e.setdefault('proofs',[]).append(x);v.setdefault('source_evidence',[]).append(x);pt=iv[0] if x['lexical_point'] else None;typed=typed or x['lexical_point'];c.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,lexical_point_ipm=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*iv,pt,'dictionary_supported_POS_lexical_point' if pt is not None else 'bounded_reconciled_POS_aggregate',canon(e),i,s));c.execute('insert into stage643_original_POS_update values(?,?,?)',(i,s,canon(x)));proofs.append(x)
   v.update(IPM=ipm,source_F=f,categories=cats,F=final,typed_frequency=typed);c.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*final,canon(v),i));c.execute('update binding set F_lower=?,F_upper=?,typed_frequency=? where membership_id in (select id from membership where lexeme_id=?)',(*final,int(typed),i));rp=json.loads(c.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);rp.update(F=final,IPM=ipm,source_F=f,categories=cats,typed_frequency=typed);c.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(rp),i))
  c.execute('update direct_preferred_model set F_lower=(select F_lower from ipm_lexeme where id=lexeme_id),F_upper=(select F_upper from ipm_lexeme where id=lexeme_id)');c.execute('delete from stage643_membership_ipm');c.execute('insert into stage643_membership_ipm select b.membership_id,s.source_id,s.lexeme_id,s.ipm_lower,s.ipm_upper,s.lexical_point_ipm,s.observed_spelling_ipm,s.state from binding b join membership m on b.membership_id=m.id join ipm_lexeme_source s on m.lexeme_id=s.lexeme_id order by 1,2')
  freq={i:([lo,hi],bool(json.loads(p)['typed_frequency'])) for i,lo,hi,p in c.execute('select id,F_lower,F_upper,payload from ipm_lexeme')};ranks={};gains=[];remaining=[]
  for tab,name in TABLES.items():
   rows=[];cnt=collections.Counter()
   for mid,p0 in a.execute('select model,payload from '+tab+' order by model'):
    r,prev,oldposs=rank_update(json.loads(p0),freq);win=r['documented_representative'];poss=r['possible_documented_representatives'];cnt['unique' if win else 'multiple' if poss else 'empty']+=1;cnt['new_winners']+=bool(win and not prev)
    if win and not prev:gains.append(dict(table=tab,model=mid,lexeme=win,F=freq[win][0]))
    if not win and tab=='stage643_model_rank':remaining.append(dict(model=mid,family=r['family'],language=r['language'],candidates=[x for x in r['documented_candidates'] if x['lexeme'] in poss]))
    rows.append(r);c.execute('update '+tab+' set payload=? where model=?',(canon(r),mid))
   gzwrite(d/name,rows);ranks[tab]=dict(cnt)
  c.commit();require(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');mutable={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model',*TABLES}
  for t, in a.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'"):
   if t in mutable:continue
   cols=len(a.execute('pragma table_info('+t+')').fetchall());q='select * from '+t+' order by '+','.join(map(str,range(1,cols+1)));require(all(x==y for x,y in itertools.zip_longest(a.execute(q),c.execute(q),fillvalue=object())),'frozen table changed '+t)
  require(a.execute('select membership_id,model_id from binding order by 1').fetchall()==c.execute('select membership_id,model_id from binding order by 1').fetchall(),'binding identity drift')
  for name,rows in [('new-IPM-evidence.jsonl.gz',proofs),('held-conflicts.jsonl.gz',held),('new-representatives.jsonl.gz',gains),('remaining-models.jsonl.gz',remaining)]:gzwrite(d/name,rows)
  gzwrite(d/'all-lexeme-source-IPM.jsonl.gz',({'lexeme':i,'source':s,'IPM':[lo,hi],'state':state,'lexical_point_ipm':point,'raw_observation':json.loads(o)} for i,s,lo,hi,state,point,o in c.execute('select a.lexeme_id,a.source_id,a.ipm_lower,a.ipm_upper,a.state,a.lexical_point_ipm,b.payload from ipm_lexeme_source a join stage643_ipm_rescan b using(lexeme_id,source_id) order by 1,2')))
  gzwrite(d/'lexeme-F.jsonl.gz',(json.loads(p) for p, in c.execute('select payload from stage643_frequency_replay order by lexeme_id')))
  gzwrite(d/'frequency-assignment.jsonl.gz',({'scope':m,'source':s,'lexeme':i,'IPM':[lo,hi],'lexical_point_ipm':pt,'observed_spelling_ipm':o,'state':st} for m,s,i,lo,hi,pt,o,st in c.execute('select * from stage643_membership_ipm order by scope,source_id')))
  counts=c.execute('select count(*),sum(ipm_upper is null),sum(lexical_point_ipm is not null),sum(ipm_lower=ipm_upper) from ipm_lexeme_source').fetchone();c.close();a.close();require(sha(base)==PIN,'input changed');r=dict(schema='stage643-original-POS-update/1',input_index_sha256=PIN,source_receipts=receipts,counts=dict(stats),new_points=sum(x['lexical_point'] for x in proofs),new_upper_caps=sum(not x['lexical_point'] for x in proofs),held_conflicts=len(held),rank_counts=ranks,frequency_counts=dict(zip(['pairs','unknown_upper','lexical_points_total','equal_bounds'],counts)),production_changed=False,stage_completed=False,global_certified=0,output_hashes={p.name:sha(p) for p in sorted(d.iterdir())});(d/'receipt.json').write_text(canon(r)+'\n');os.replace(d,out);return r
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--index',type=Path,required=True);p.add_argument('--dictionary-artifacts',type=Path,required=True);p.add_argument('--raw',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(canon(run(a.index,a.dictionary_artifacts,a.raw,a.out)))
