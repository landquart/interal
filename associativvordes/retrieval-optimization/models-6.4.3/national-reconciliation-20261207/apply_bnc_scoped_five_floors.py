#!/usr/bin/env python3
"""Replay five original BNC contextual floors in an isolated experimental clone."""
import argparse,hashlib,json,math,os,re,shutil,sqlite3,tempfile,zipfile
from pathlib import Path
from full_scan import recalc,meet,canon
from reconcile_national_formation import require,digest
BASE={'less':'4d61663ca539c1f804cb851d92c26b2662e0ae2032aae75ff35ff2a6d37c0861','cond':'1faa8cecdec72e0d1ad0ffd833eeba017e766e1e09fd0f165b9c48d838141fe8'}
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'
PROOF='333edbf82c30aaf62083ec6616cf5516b9fe88bf681c27c6f5ff757f0d1ac09f'
FILES={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
       'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
       'bnc-doc.num.xz':'c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040',
       'en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
APPROVED='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
SE=re.compile(rb'<s\b[^>]*\bn="(\d+)"[^>]*>.*?</s>',re.S)
TO=re.compile(rb'<w\b([^>]*)>([^<]*)</w>')
ATTR=re.compile(rb'([a-zA-Z5]+)="([^"]*)"')
TARGET={'consonant':('SUBST',4),'fragile':('ADJ',5),'temporal':('ADJ',6),'creed':('SUBST',7),'purgatory':('SUBST',94)}
def verify_sources(proof,root,ap):
    require(digest(proof)==PROOF and digest(ap)==APPROVED,'approved corpus or exact review packet changed')
    for f,h in FILES.items():require(digest(root/f)==h,'publisher file changed: '+f)
    rows={w:n for p in json.loads(ap.read_bytes()).values() for w,n in p.items()}
    packet=[json.loads(line) for line in proof.read_text().splitlines()]
    require({x['word'] for x in packet}==TARGET.keys() and len(packet)==len(TARGET),'context proof set changed')
    docs={}
    with zipfile.ZipFile(root/'edition.zip') as ar:
        for q in packet:
            w=q['word'];pos,n=TARGET[w]
            require(q['previous_context_not_added'] and q['approved_source']==S and
                    q['IPM']==[n*10**12//q['denominator']/10**6,rows[w]] and q['denominator']==95796123,
                    'context floor count, denominator or prior upper changed')
            seen=set()
            for doc,h,sent,ix,form,tag,*history in q['exact_witnesses']:
                k=(doc,sent,ix)
                require(k not in seen,'duplicate contextual witness')
                seen.add(k)
                if doc not in docs:
                    raw=ar.read(doc);sha=hashlib.sha256(raw).hexdigest()
                    docs[doc]=(sha,{s[1].decode():TO.findall(s[0]) for s in SE.finditer(raw)})
                sha,idx=docs[doc]
                require(h==sha and sent in idx and 0<ix<=len(idx[sent]),'no original XML token at exact offset')
                token=idx[sent][ix-1];a=dict(ATTR.findall(token[0]))
                require((a[b'hw'].decode(),a[b'pos'].decode(),a[b'c5'].decode(),token[1].decode().strip().casefold())
                        ==(w,pos,tag,form.strip().casefold()),'original exact word/POS evidence changed')
            require(len(seen)==n,'contribution count differs')
    return len(docs)

def update(src,dst,pr,proof):
 base=sqlite3.connect(src.resolve().as_uri()+'?mode=ro',uri=True)
 shutil.copyfile(src,dst);db=sqlite3.connect(dst)
 db.execute('pragma foreign_keys=on');db.execute('begin immediate')
 cfg={s:json.loads(p)['lock'] for s,p in db.execute("select id,payload from ipm_source where language='en'")}
 stats=[]
 for x in map(json.loads,proof.open()):
  si=x['approved_source'];b=x['base'];i,ms,mid,word=b['lexeme'],b['membership'],b['model'],x['word']
  z=db.execute('select m.sense_id,m.lexeme_id,m.payload,b.model_id,b.F_lower,b.F_upper from membership m join binding b on m.id=b.membership_id where m.id=?',(ms,)).fetchone()
  assert z[:2]==(b['sense'],i) and z[3]==mid and json.loads(z[2])['gloss']==b['gloss']
  assert not db.execute("select 1 from residual where id=? union select 1 from owner_model_resolution where scope=? union select 1 from suspended_experimental_binding where scope=?",(ms,ms,ms)).fetchone()
  row=db.execute('select ipm_lower,ipm_upper,lexical_point_ipm,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',(i,si)).fetchone()
  ipm=meet(row[:2],x['IPM']);assert ipm[0]>row[0] and ipm[1]==row[1] and row[2] is None
  pl=json.loads(db.execute('select payload from ipm_lexeme where id=?',(i,)).fetchone()[0]);e=json.loads(row[-1]);assert not pl['conflicts'] and not e['sense_IPM_certified']
  assert pl['IPM'][si]==list(row[:2]);pl['IPM'][si]=ipm
  pl['source_F'],pl['categories']=recalc(cfg,pl['IPM']);ff=pl['source_F']
  for _,prior in pl['legacy_F_constraints']:ff=meet(ff,prior)
  ff=meet(ff,list(z[4:]))
  assert ff[0]>z[4] and ff[1]<=z[5]+1e-10
  ev=dict(kind='new_witnessed_BNC_context_floor',sha256=digest(proof),source=si,IPM=ipm,word=word,scope=ms,no_points_assigned=True)
  pl.update(F=ff,typed_frequency=True);pl['source_evidence'].append(ev);e['proofs'].append(ev)
  state='verified_exact_contextual_lexical_floor'
  db.execute('update ipm_lexeme_source set ipm_lower=?,ipm_upper=?,state=?,evidence=? where lexeme_id=? and source_id=?',(*ipm,state,canon(e),i,si))
  db.execute('update ipm_lexeme set F_lower=?,F_upper=?,payload=? where id=?',(*ff,canon(pl),i))
  pff=json.loads(db.execute('select payload from stage643_frequency_replay where lexeme_id=?',(i,)).fetchone()[0]);pff.update({k:pl[k] for k in ('F','IPM','categories','source_F','typed_frequency')})
  db.execute('update stage643_frequency_replay set payload=? where lexeme_id=?',(canon(pff),i))
  assert db.execute('select count(*) from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(i,)).fetchone()[0]==1
  db.execute('update binding set F_lower=?,F_upper=?,typed_frequency=1 where membership_id=?',(*ff,ms))
  db.execute('update direct_preferred_model set F_lower=?,F_upper=? where lexeme_id=?',(*ff,i))
  db.execute('update stage643_membership_ipm set ipm_lower=?,ipm_upper=?,state=? where lexeme_id=? and source_id=?',(*ipm,state,i,si))
  for t in ('stage643_model_rank','stage643_working_rank'):
   q=json.loads(db.execute('select payload from '+t+' where model=?',(mid,)).fetchone()[0]); rr=q['documented_candidates']; found=[v for v in rr if v['lexeme']==i]; assert len(found)==1
   found[0].update(F=ff,typed_frequency=True)
   floor=max(v['F'][0] for v in rr);possible=sorted(v['lexeme'] for v in rr if v['F'][1]>=floor)
   assert set(possible)<=set(q['possible_documented_representatives'])
   winner=possible[0] if len(possible)==1 else None
   p=json.loads(db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(mid,t)).fetchone()[0])
   h=[u for u in p['recorded_competitors'] if u[-1]>=floor]
   status=('documented_intervals_overlap' if not winner else 'coverage_recheck_required' if q['new_or_changed_model_competitor_coverage_requires_recheck'] else 'recorded_competitor_not_strictly_bounded' if h else 'unique_in_documented_and_current_recorded_pool')
   confirmed=winner if status=='unique_in_documented_and_current_recorded_pool' else None
   for k in ('captured_representative_with_previous_coverage','strict_representative_within_documented_and_recorded_residual_pool'):assert q[k] is None or q[k]==winner
   assert not p['coverage_complete'] and not p['global_certified'] and not q['global_certified']
   p.update(documented_representative=winner,possible_documented_representatives=possible,representative_F_lower=floor if winner else None,unbounded_or_overlapping_recorded_competitors=h,strict_recorded_representative=confirmed,status=status)
   q.update(documented_representative=winner,possible_documented_representatives=possible,frequency_bounds=[floor,max(v['F'][1] for v in rr)],strict_representative_within_documented_and_recorded_residual_pool=confirmed,current_recorded_pool_status=status)
   db.execute('update '+t+' set payload=? where model=?',(canon(q),mid));db.execute('update stage643_current_recorded_pool set payload=? where rank_table=? and model=?',(canon(p),t,mid))
  stats.append(dict(word=word,scope=ms,new_source_IPM=ipm,old_F=list(z[4:]),new_F=ff,remaining_possible=possible,documented=winner))
 db.commit()
 assert db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall()
 for t in ('membership','lexical_identity','residual','owner_model_resolution','ipm_spelling','ipm_source','suspended_experimental_binding'):
  a=base.execute(f'select * from {t} order by 1,2').fetchall();assert db.execute(f'select * from {t} order by 1,2').fetchall()==a
 assert db.execute('select membership_id,model_id from binding order by 1,2').fetchall()==base.execute('select membership_id,model_id from binding order by 1,2').fetchall()

 db.close();base.close()
 return dict(lane=pr,input_sha256=digest(src),output_sha256=digest(dst),changes=stats,proof_sha256=PROOF,
             no_source_point_added=True,no_global_certification_claim=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for x in ('base','packet','bnc-original','approved','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--lane',choices=tuple(BASE),required=True);a=p.parse_args()
    require(digest(a.base)==BASE[a.lane] and not a.out.exists(),'checkpoint drift or output exists')
    docs=verify_sources(a.packet,a.bnc_original,a.approved)
    a.out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out.parent) as tmp:
        dst=Path(tmp)/'index.sqlite'
        r=update(a.base,dst,a.lane,a.packet)
        os.replace(dst,a.out)
    r['exact_source_documents_verified']=docs
    a.out.with_suffix('.json').write_text(canon(r)+'\n')
    print(canon(r))
