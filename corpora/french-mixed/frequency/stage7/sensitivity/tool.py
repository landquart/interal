#!/usr/bin/env python3
"""Read-only Stage 7 diagnostics. Uses confirmed R4 counts and context denominators, never updates the D415 index."""
from collections import Counter, defaultdict
from contextlib import contextmanager
import argparse, csv, gzip, hashlib, io, itertools, json, sqlite3, unicodedata
from decimal import Decimal, ROUND_HALF_EVEN
from pathlib import Path
C03='a3eb010a995809512662c7afc0c47b8c30f28638d29dc864a913a5acc8acbbb4'
KEY_SHA='2a358fac9be5ca71e890cfea34de44d63d5a93bc4be5efa1012cc7c4fcad4a71'
D415_SHA='926c4b6c8b96800dc8d86191a157774248f85784ae5c0eb9470a1fba5629e292'
POS={'noun':'NOUN','verb':'VERB','adj':'ADJ','adv':'ADV','prep':'ADP'}
Q=Decimal('0.000001')
def sha(path):
 with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def ipm(n,N):return '' if not N else format((Decimal(n)*1000000/Decimal(N)).quantize(Q,rounding=ROUND_HALF_EVEN),'f')
def projection(l):return unicodedata.normalize('NFC',l).casefold().replace('’',"'").replace('‑','-').replace('‐','-')
def band(n):return '1' if n==1 else '2_9' if n<10 else '10_99' if n<100 else '100_999' if n<1000 else 'at_least_1000'
@contextmanager
def tab(path,header):
 with path.open('wb') as outer,gzip.GzipFile(filename='',fileobj=outer,mode='wb',mtime=0,compresslevel=5) as z,io.TextIOWrapper(z,encoding='utf-8',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(header);yield w
def extrema(n,N,cg,groups):
 # Each item is (remaining numerator, remaining denominator, omitted group).
 # Compare exact integer fractions; group bytewise sorted upstream, first tied wins.
 low=high=None
 for g,ng in groups:
  if ng<=0 or ng==N:continue
  left,den=n-cg.get(g,0),N-ng
  assert 0<=left<=den
  if low is None or left*low[1] < low[0]*den:low=(left,den,g)
  if high is None or left*high[1] > high[0]*den:high=(left,den,g)
 if low is None:return [],[],False,False
 return low,high,low[0]*N*2<=n*low[1],high[0]*N>=2*n*high[1]
def write_json(p,value):p.write_text(json.dumps(value,ensure_ascii=False,indent=2,sort_keys=True)+'\n')
def run(dbp,keys,out,partial=False):
 out.mkdir(parents=True,exist_ok=True)
 if any(out.iterdir()):raise ValueError('refuse nonempty result directory')
 assert sha(keys)==KEY_SHA
 projection_input=[json.loads(line) for line in keys.read_text().splitlines() if line.strip()]
 targets={r['surface']:r for r in projection_input}
 assert len(targets)==len(projection_input)==1302 and all(projection(s)==s for s in targets)
 targetpairs={(s,POS[z[2]]) for s,r in targets.items() for z in r['source_rows']}
 mids=[z[0] for r in projection_input for z in r['source_rows']]
 assert len(mids)==len(set(mids))==1364
 # All counts and denominators are from one WAL snapshot; compare numerical tables, never the transient physical SQLite files.
 c=sqlite3.connect(dbp.resolve().as_uri()+'?mode=ro',uri=True)
 c.execute('PRAGMA query_only=ON');c.execute('PRAGMA temp_store=MEMORY');c.execute('BEGIN')
 assert c.execute('PRAGMA query_only').fetchone()==(1,)
 meta=dict(c.execute("select k,v from meta where k in ('policy','patch','mask','corpus','mwt_receipt_catalog_sha256','complete','reducer','docmask') order by k"))
 assert json.loads(meta['corpus'])==C03 and 'mwt_receipt_catalog_sha256' in meta, 'not pinned R4'
 nb,lo_i,hi_i,D,W,N,confirmed,unknown=c.execute('select count(*),min(idx),max(idx),sum(docs),sum(source_words),sum(N),sum(counted),sum(unknown) from block').fetchone()
 assert nb>0 and (lo_i,hi_i)==(0,nb-1) and confirmed+unknown==N
 if not partial:assert (nb,D,W,meta.get('complete'))==(1425,233463,46124167,'true')
 gs,ss=Counter(),Counter()
 group_audit=[]
 for src,genre,d,u,docs,words in c.execute('select src,genre,N,unknown,docs,source_words from denominator order by src,genre'):
  assert 0<=u<=d and d>0
  gs[genre]+=d;ss[src]+=d
  group_audit.append(dict(source=src,genre=genre,documents=docs,source_words=words,N=d,confirmed=d-u,unconfirmed=u))
 assert sum(gs.values())==sum(ss.values())==N
 assert (sum(g['confirmed'] for g in group_audit),sum(g['unconfirmed'] for g in group_audit),sum(g['documents'] for g in group_audit),sum(g['source_words'] for g in group_audit))==(confirmed,unknown,D,W)
 G,S=sorted(gs.items()),sorted(ss.items())
 stats=defaultdict(Counter); pos_tot=Counter(); memberships=defaultdict(lambda:defaultdict(Counter))
 bands=Counter(); confirmed_total=0; row_count=0; global_lemmas=0; oldlemma=None
 with tab(out/'leave_one_out.private.tsv.gz',['lemma','UPOS','confirmed_n','global_N','global_lower_IPM','positive_sources','tested_sources','omit_source_for_minimum','minimum_source_LOO_IPM','omit_source_for_maximum','maximum_source_LOO_IPM','positive_genres','tested_genres','omit_genre_for_minimum','minimum_genre_LOO_IPM','omit_genre_for_maximum','maximum_genre_LOO_IPM']) as w:
  q=c.execute('select lemma,pos,src,genre,n from counts order by lemma collate binary,pos collate binary,src collate binary,genre collate binary')
  for (l,p),entries in itertools.groupby(q,lambda x:(x[0],x[1])):
   if l!=oldlemma:global_lemmas+=1;oldlemma=l
   cg,cs=Counter(),Counter();n=0
   for _,_,s,g,v in entries:
    assert v>0;n+=v;cs[s]+=v;cg[g]+=v
   if projection(l) in targets:memberships[projection(l)]['confirmed'][(l,p)]+=n
   confirmed_total+=n;row_count+=1;b=band(n);bands[b]+=1;pos_tot[p]+=n
   vals=[];sig=stats[b]
   for tag,counts,groups in [('source',cs,S),('genre',cg,G)]:
    low,high,half,double=extrema(n,N,counts,groups)
    vals.extend([len(counts),sum(0<v<N for _,v in groups),low[2] if low else '',ipm(*low[:2]) if low else '',high[2] if high else '',ipm(*high[:2]) if high else ''])
    if low:
     sig['testable_'+tag]+=1
     if low[0]==0:sig['confirmed_count_zero_after_one_'+tag+'_omission']+=1
     if half:sig['one_'+tag+'_omission_halves_or_worse']+=1
     if double:sig['one_'+tag+'_omission_doubles_or_more']+=1
   w.writerow([l,p,n,N,ipm(n,N),*vals])
 assert confirmed_total==confirmed
 # Full candidate scan but retain only the user's target keys. No candidate becomes accepted because of this comparison.
 scanned_u=0
 for l,p,un in c.execute('select lemma,pos,sum(n) from uncertain group by lemma,pos'):
  scanned_u+=un; sk=projection(l)
  if sk in targets:memberships[sk]['candidate'][(l,p)]+=un
 assert scanned_u==unknown
 allrows=0;target_ret=Counter();target_mem=Counter();target_numbers=Counter()
 with tab(out/'D415_all_memberships.private.tsv.gz',['membership_id','lexeme_id','projected_D415_surface','D415_POS','UPOS_exact_match','same_surface_UPOS_number_of_memberships','sense_separation','confirmed_same_lemma_UPOS_lower_count','IPM_lower_bound_if_positive','unverified_same_candidate_UPOS','confirmed_other_UPOS','unverified_other_UPOS','AUX_diagnostic_only_confirmed_if_D415_verb','AUX_diagnostic_only_candidate_if_D415_verb','target_status','spellings_seen_confirmed','spellings_seen_candidate']) as w:
  for s,r in sorted(targets.items()):
   h,m=memberships[s]['confirmed'],memberships[s]['candidate']
   same=Counter(POS[z[2]] for z in r['source_rows'])
   for expected,npairs in sorted(same.items()):
    nc=sum(n for (l,p),n in h.items() if p==expected);nu=sum(n for (l,p),n in m.items() if p==expected)
    oc=sum(h.values())-nc;ou=sum(m.values())-nu
    status=('confirmed_frequency_lower_bound' if nc else 'unconfirmed_candidate_only_at_target_POS' if nu else 'other_POS_only' if oc+ou else 'no_equal_projected_candidate_observed_not_zero')
    target_ret[status]+=1;target_mem[status]+=npairs
    if npairs>1:target_numbers['shared_POS_strata']+=1;target_numbers['memberships_in_shared_strata']+=npairs
    if oc:target_numbers['targetpairs_with_other_confirmed_POS']+=1
    vs=lambda dd:json.dumps(sorted({l for l,p in dd if p==expected}),ensure_ascii=False,separators=(',',':'))
    a,b=(sum(n for (_,p),n in h.items() if p=='AUX'),sum(n for (_,p),n in m.items() if p=='AUX')) if expected=='VERB' else ('','')
    for mid,lexid,projectpos in r['source_rows']:
     if POS[projectpos]!=expected:continue
     allrows+=1;w.writerow([mid,lexid,s,projectpos,expected,npairs,'surface_POS_only_no_sense_allocation',nc,ipm(nc,N) if nc else '',nu,oc,ou,a,b,status,vs(h),vs(m)])
 assert allrows==sum(target_mem.values())==1364 and sum(target_ret.values())==len(targetpairs)==1302
 c.rollback();c.close()
 write_json(out/'summary.json',dict(language='fr',mode='PARTIAL_PREFIX_NOT_A_CORPUS_RATE' if partial else 'verified_full_R4',corpus_SHA256=C03,D415_projection_SHA256=KEY_SHA,D415_native_SHA256=D415_SHA,blocks=nb,documents=D,source_words=W,N=N,confirmed=confirmed,unconfirmed=unknown,pooled_confirmed_lemmas=global_lemmas,pooled_confirmed_lemma_POS=row_count,
         counts_by_stratum=dict(bands),sensitivity_by_stratum={k:dict(v) for k,v in stats.items()},num_genres=len(gs),num_sources=len(ss),by_source_genre_denominators=group_audit,by_UPOS_confirmed=dict(pos_tot),
         D415=dict(checked_unique_surface_POS=len(targetpairs),checked_memberships=allrows,unique_surfaces=len(targets),status_unique_surface_POS=dict(target_ret),status_memberships_duplicate_frequencies_must_not_be_added=dict(target_mem),homonym_notes=dict(target_numbers)),
         component_fingerprints={k:json.loads(v) for k,v in meta.items() if k!='complete'},
         semantics=['Fixed single-corpus R4 lexical-alpha word denominator; no retagging or genre reweighting. Removing a group retains its complementary numerator and denominator. Descriptive sensitivity, not a population survey or confidence interval.',
                    'Frequency in these tables is evidence-confirmed occurrences divided by all eligible occurrences; unresolved candidates are never zeros or verified occurrences. A zero lower bound after omission is not proof of true absence.',
                    'D415 comparison uses NFC, casefold, curly/straight apostrophe and three presentation hyphens; each matcher lists observed exact original lemma spellings. D415 same lemma/UPOS shared across memberships is not sense-disambiguated and cannot be summed. VERB is kept distinct from AUX.']))
 names=['D415_all_memberships.private.tsv.gz','leave_one_out.private.tsv.gz','summary.json']
 (out/'SHA256SUMS').write_text(''.join(f'{sha(out/f)}  {f}\n' for f in names))
 return dict(blocks=nb,N=N,confirmed=confirmed,checked_memberships=allrows,checked_surface_pos=len(targetpairs),counts_sha=sha(out/'SHA256SUMS'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('db',type=Path);p.add_argument('targets',type=Path);p.add_argument('out',type=Path);p.add_argument('--partial',action='store_true');a=p.parse_args()
 print(json.dumps(run(a.db,a.targets,a.out,a.partial),sort_keys=True))
