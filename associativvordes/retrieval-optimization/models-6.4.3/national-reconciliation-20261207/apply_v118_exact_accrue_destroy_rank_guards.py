#!/usr/bin/env python3
"""Retire two whole-literal external comparisons from exact local model ranks only."""
import argparse,gzip,hashlib,json,os,re,shutil,sqlite3,tarfile,tempfile,zipfile
from pathlib import Path
from apply_v104_exact_corp_vert import normalized,text,ARCH
from reconcile_national_formation import canon,digest,require
T='stage643_v118_two_prior_exact_literal_rank_guards'
BASE={'less':'64e8f7d7623e5289116f9e82599213eceeea0bc40ef683cdfed3ff7185192d35',
      'cond':'493bfe57c569ef96a06b95a3e97599540c9803ffec2d77317ed576ae0f4965cf'}
M={'accrue':'stage643:model:cresc:en:prefix:addition:ad','destroy':'stage643:model:struct:en:prefix:away:de'}
W=set(M)
S={'accrue':'et11:membership:3203','destroy':'et11:membership:11281'}
ED='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
GC='22416f6f36175b160dc388b7547512514d464473cf7d7c898d738efb26c51d42'
GUARD='557a7aada92a941b2675db23a81dd15e2816667aa1c223d260d2ebfd6549e5ae'
INV='7e52c4b96345cf0a3178f44ed5652a5d0f03b14ec1dd54ee807a4f8238ef1f1f'
RANKS=('stage643_model_rank','stage643_working_rank')
sha=lambda b:hashlib.sha256(b).hexdigest()
def scan(f):
 require(digest(f)==ED,'only frozen approved whole English source edition is eligible')
 found={w:[]for w in W}
 with gzip.open(f,'rb')as a:
  for i,b in enumerate(a,1):
   if b'accrue'not in b.lower()and b'destroy'not in b.lower():continue
   j=json.loads(b);n=j.get('word','').casefold()
   if j.get('lang_code')=='en' and n in W:
    tags=[(j.get('pos'),x.get('id')) for x in j['senses']if x.get('alt_of')or x.get('form_of')]
    found[n].append(dict(line=i,word=j['word'],pos=j['pos'],edition=ED,raw_sha256=sha(b.rstrip(b'\r\n')),
      etymology=j['etymology_text'],slots=[x['id']for x in j['senses']],alternate_lexical_identity_slots=tags))
 return i,found
def run(n,proof,archive,frozen,policy,prev,out,lane):
 require(not out.exists() and digest(prev)==BASE[lane] and digest(archive)==ARCH,'strict base preimage')
 p=proof/'v117-accrue-destroy-exact-whole-literal-form-only-guard.jsonl';q=proof/'whole-form-frozen-inventory.json'
 require(digest(p)==GUARD and digest(q)==INV,'independent reviewed packet changed')
 allp=[g for g in map(json.loads,p.read_bytes().splitlines())if g['lane']==lane]
 inv=json.loads(q.read_bytes())
 # Complete scan is independently reproducible with scan(); the approved compressed
 # hash and each short physical locus are rechecked on both append/replay runs.
 require(digest(frozen)==ED and inv['fully_read_lines']==1499161 and inv['archive_sha256']==ED,'not the independently fully scanned frozen file')
 byline={x['line']:x for x in inv['english_exact_casefold']}
 require(set(byline)=={2320,2321,18560},'expected whole English literal inventory count')
 frozen_exact={w:[]for w in W}
 with gzip.open(frozen,'rb')as a:
  for i,b in enumerate(a,1):
   if i not in byline:continue
   j=json.loads(b);n0=j['word'];y=byline[i]
   require(j['lang_code']=='en' and (n0,j['pos'],j.get('etymology_text'),sha(b.rstrip(b'\n')))==(y['word'],y['pos'],y['etymology'],y['raw_sha256'])and
      [v['id']for v in j['senses']]==y['slots']and not any(x.get('form_of')or x.get('alt_of')for x in j['senses']),
      'independently verified frozen physical lexical locus differs')
   frozen_exact[n0].append(y)
   if i==max(byline):break
 g=n/'v91-bulk-exact/gcide-0.54.tar.xz';require(digest(g)==GC,'locked historical original dictionary mismatch')
 with tarfile.open(g,'r:xz')as a:original={m:a.extractfile(m).read()for m in ('gcide-0.54/CIDE.A','gcide-0.54/CIDE.D')}
 edits={}
 with sqlite3.connect(prev.resolve().as_uri()+'?mode=ro',uri=True)as db,zipfile.ZipFile(archive)as za:
  ac={}
  def formal(g):
   f=g.get('file','database/form_assertions.jsonl')
   if f not in ac:ac[f]=za.read(f).splitlines(keepends=True)
   b=ac[f][g['line']-1];require(g.get('raw_sha256',g.get('sha256'))in {sha(b),sha(b.rstrip(b'\r\n'))} and json.loads(b)==g['payload'],'authoritative ET11 physical archive record changed')
   return g['payload']
  for a in allp:
   w=a['word'];m=M[w]
   require(a['archive_sha256']==ARCH and a['database_sha256']==BASE[lane] and a['policy_sha256']==digest(policy) and
       a['model']==m and a['identity_not_inferred'] and a['no_database_or_rank_write_in_this_review']and
       a['proposal']=='remove_only_exact_current_bare_external_comparator_under_documented_family_form_boundary','review preimage/protection mismatch')
   require(a['inventory_file_sha256']==INV and frozen_exact[w]==a['exact_whole_source_inventory'] and
    a['source_variant_count']==len(frozen_exact[w])==({'accrue':2,'destroy':1}[w])and
    all(not x['alternate_lexical_identity_slots'] for x in frozen_exact[w]),'whole exact word includes a second unverified morphological identity')
   docs={k:formal(y)for k,y in a['et11_old_form_only_exclusion'].items()}
   j=docs['decisions']
   require(j['membership_id']==S[w] and j['working_decision']=='excluded_from_working_register' and j['correction_status']=='removed' and
          j['exclusion_class']=='provisional_form_screen' and 'не сохраняется допустимый различимый корневой элемент' in j['reason'] and
          docs['lexemes']['original_spelling']==w,'older protected form exclusion not exact')
   fm={formal(t)['raw']['candidate_form']for t in a['family_archived_form_boundaries']}
   require(fm==set(('creas crec crement cres cresc cret croiss kremen kres kret' if w=='accrue'else 'stru struc struct struk strukt').split())and
        not any(x in w for x in fm),'validated approved exact CRESC/STRUCT forms changed')
   for k0 in a['approved_lexical_authority']:
    b=original[k0['member']];z=b[k0['byte_offset']:k0['byte_stop']]
    require(k0['archive_sha256']==GC and sha(b)==k0['member_sha256'] and sha(z)==k0['block_sha256'],'original donor entry span changed')
    for tag,label in ((b'ety','etymology_sha256_list'),(b'def','definition_sha256_list')):
     require([sha(x)for x in re.findall(rb'<'+tag+rb'>(.*?)</'+tag+rb'>',z,re.S)]==k0[label],'word-specific donor locus changed')
   g0=a['authority'];f=n/'en-prior-supported-v117'/g0['path'];out0=text(f)
   require(digest(f)==g0['body_sha256'] and all(any(normalized(z)in t for t in out0)for z in g0['markers']),'exact independent publisher source missing')
   p=n/f'active-handoff-v117/{lane}/{lane}-exact-recorded-competition.jsonl.gz'
   r0=a['rank_export'];b=gzip.open(p,'rb').readlines()[r0['line']-1]
   q=json.loads(b)
   require(digest(p)==r0['file_sha256'] and r0['sha256']in {sha(b),sha(b.rstrip(b'\n'))} and q==r0['row'] and
     q['model']==m and q['ref']==w and q['kind']=='external' and q['unmerged_rank_identity'],'only a live bare outside comparison can be retired')
   require(len(q['prior_occurrences'])==1 and q['prior_occurrences'][0]['possible_origins']==[dict(has_ledger=True,word=w)],
      'current outside grammar or identity was not precisely isolated')
   require(not db.execute("select 1 from lexical_identity where lower(word)=? and language='en'",(w,)).fetchone()
       and not db.execute('select 1 from membership where id=?',(S[w],)).fetchone(),'would affect an existing live lexeme or archive exclusion')
   for t in ('residual','intake_identity','owner_model_resolution','direct_model_review'):
    x='id'if t in ('residual','intake_identity')else'scope'
    require(not db.execute('select 1 from '+t+' where '+x+'=? or (json_extract(payload,\'$.language\')=\'en\' and (lower(json_extract(payload,\'$.word\'))=? or lower(json_extract(payload,\'$.lemma\'))=?)) limit 1',
                        (S[w],w,w)).fetchone(),'active protected scope or possible later decision')
   for x in a['rank_mirror_projections']:
    t=x['rank_table'];require(t in RANKS,'unrecognized rank mirror')
    pp,=db.execute('select payload from stage643_current_recorded_pool where model=? and rank_table=?',(m,t)).fetchone()
    rr,=db.execute('select payload from '+t+' where model=?',(m,)).fetchone()
    r,p=json.loads(rr),json.loads(pp);i=x['ordinal'];z=x['exact_row'];rows=p['recorded_competitors']
    require((sha(pp.encode()),sha(rr.encode()),rows[i])==(x['pool_sha256'],x['rank_sha256'],z) and z[:2]==['external',w] and rows.count(z)==r['open_external_competitors'].count(z[1:3])==1
           and not p['global_certified']and not p['strict_recorded_representative'],'morphology proof cannot change any incumbent')
    before=p['unbounded_or_overlapping_recorded_competitors'];surv=[v for v in rows if v!=z];over=[v for v in before if v!=z]
    require([dict(kind=v[0],ref=v[1]) for v in over]==x['surviving_overlaps'] and len(over)==x['unchanged_other_overlapping_count']>0 and x['remaining_strictly_bounded_if_justified'] is False,
       'cannot certify when remaining proposals still overlap')
    p['recorded_competitors']=surv;p['unbounded_or_overlapping_recorded_competitors']=over
    r['open_external_competitors']=[v for v in r['open_external_competitors']if v!=z[1:3]]
    edits[m,t]=(p,r,dict(model=m,rank_table=t,lane=lane,exact_retired_external=z,scope_only=True,old_protected_exclusion=S[w],
     independent_source_inventory=a['exact_whole_source_inventory'],prior_source_origin_links=q['prior_occurrences'],
     other_overlaps_retained=len(over),inventory_memberships_frequencies_unchanged=True,global_certified=False))
 require(set(edits)=={(m,t)for m in M.values()for t in RANKS},'both exact models and two mirrors required')
 with tempfile.TemporaryDirectory(dir=out.parent)as tmp:
  v=Path(tmp)/'index.sqlite';shutil.copyfile(prev,v)
  with sqlite3.connect(v)as db:
   db.execute('begin immediate')
   db.execute('create table '+T+'(rank_table text,model text,payload text not null,primary key (rank_table,model)) without rowid')
   for (m,t),(p,r,h)in sorted(edits.items()):
    db.execute('update stage643_current_recorded_pool set payload=? where model=? and rank_table=?',(canon(p),m,t))
    db.execute('update '+t+' set payload=? where model=?',(canon(r),m))
    db.execute('insert into '+T+' values (?,?,?)',(t,m,canon(h)))
   db.commit(); require(db.execute('pragma quick_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
  os.replace(v,out)
 return dict(lane=lane,input_sha256=BASE[lane],output_sha256=digest(out),remove_exact_bare_comparators_per_mirror=2,
    new_rank_or_membership_or_frequency_mutation=False)
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','proof','archive','frozen','policy','prev','out'):p.add_argument('--'+k,type=Path,required=True)
 p.add_argument('--lane',choices=('less','cond'),required=True)
 a=p.parse_args();print(canon(run(a.national,a.proof,a.archive,a.frozen,a.policy,a.prev,a.out,a.lane)))
