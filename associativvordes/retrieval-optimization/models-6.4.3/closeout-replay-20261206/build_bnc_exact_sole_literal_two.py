"""Verify the frozen BNC exact-literal POS census and recipient identity for credibility/finality."""
import collections as C,gzip,hashlib,json,re,sys
from pathlib import Path
from decimal import Decimal as E,ROUND_HALF_UP
from automatic_frequency import dbread,digest,recalc,intersect
D,I,RAW,LUT,N,FREQ=map(Path,sys.argv[1:]); a=dbread(I)
S='en/bnc-clean2.lemmatized_spacy_ipm6.json'; DEN=95796123
AP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
NP='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
XML='5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5'
pin=dict(raw=digest(RAW),lookup=digest(LUT),native=digest(N),approved=digest(FREQ))
assert tuple(pin.values())==('5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e','8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05',NP,AP)
def secure(n,h):
 b=gzip.decompress((D/(n+'.jsonl.gz')).read_bytes()); assert hashlib.sha256(b).hexdigest()==h and h in json.loads((D/(n+'-receipt.json')).read_text()).values()
 pin[n]=h; return {q['word']:q for q in map(json.loads,b.splitlines())}
diag=secure('bnc-complete-tagged-lexical-diagnostics','af6669de73d78b65af8ef6dbbc243ff406893a8d2ca3a6fb510aac182c3a402e')
old=secure('bnc-original-spacy-contributor-replay','0371927ec9cff88c64d8e6703b672377e8d44dd6788962bd163df85d24b3d25c')
assert json.loads((D/'bnc-complete-tagged-lexical-diagnostics-receipt.json').read_text())['download_sha256']==XML
W={'credibility':(3139,6433,984,[]),'finality':(4213,23072,136,[['SUBST','NN2','finalities',1]])}
P={w:x for r in json.loads(FREQ.read_bytes(),parse_float=E).values() for w,x in r.items() if w in W}
assert set(P)==set(W)
l=json.loads(gzip.decompress(LUT.read_bytes())); R=C.defaultdict(list)
for i,b in enumerate(RAW.open(),1):
 w,x,*_=b.rstrip('\r\n').split('\t'); k=l.get(w,w)
 if k in W:R[k].append([i,w,int(x)])
assert i==109083 and set(R)==set(W)
p=re.compile(rb'"word"\s*:\s*"(?:credibility|finality)"'); H=C.defaultdict(list)
for n,b in enumerate(gzip.open(N,'rb'),1):
 if not p.search(b):continue
 q=json.loads(b); w=q.get('word');p0=q.get('pos')
 if w not in W or q.get('lang_code')!='en':continue
 slots={j:x['glosses'] for j,x in enumerate(q.get('senses',[])) if x.get('glosses') and not x.get('form_of') and not x.get('alt_of')}
 if slots:H[w].append(dict(line=n,word=w,pos=p0,etymology_number=q.get('etymology_number'),raw_sha256=hashlib.sha256(b).hexdigest(),slots=slots,etymology_text=q.get('etymology_text')))
assert n==1499161
src={i:json.loads(p)['lock'] for i,p in a.execute("select id,payload from ipm_source where language='en'")}; assert src[S]['sha256']==AP
proof=[]
for w,(idx,line,c,allowed_excluded) in sorted(W.items()):
 s=diag[w]; assert R[w]==old[w]['original_raw_contributors']==[[line,w,c]]
 assert s['literal_full_BNC_and_sharoff_counts_coincide'] and (s['literal_surface_count'],s['literal_sharoff_count'])==(c,[line,c])
 selected=[z for z in s['selected_wordform_tokens'] if z[2].casefold()==w]; exc=[z for z in s['selected_wordform_tokens'] if z[2].casefold()!=w]
 assert exc==allowed_excluded and sum(z[3] for z in selected)==c and {(z[0],z[1]) for z in selected}=={('SUBST','NN1')}
 val=(E(c)*1000000/E(DEN)).quantize(E('.000001'),rounding=ROUND_HALF_UP)
 assert val==E(old[w]['printed_IPM'])==E(s['published_frequency'])==P[w]
 h,=H[w]; assert h['word']==w and h['pos']=='noun' and h['etymology_number'] is None
 le=f'et11:lexeme:{idx}'; assert a.execute("select id from ipm_lexeme where language='en' and lower(word)=lower(?)",(w,)).fetchall()==[(le,)]
 q,=a.execute('select m.id,m.sense_id,m.family,b.model_id,m.payload from binding b join membership m on m.id=b.membership_id where m.lexeme_id=?',(le,)).fetchall(); ms,se,fa,mo,ar=q;assert ms==f'et11:membership:{idx}' and se==f'et11:sense:{idx}'
 assert not a.execute('select 1 from residual where id=? union select 1 from owner_model_resolution where scope=?',(ms,ms)).fetchone()
 ar=json.loads(ar); gl=ar['gloss']; assert ar['authority']=='exact_confirmed_archive_scope'
 if w=='finality':
  assert any(gl in z for z in h['slots'].values())
  archive=ar['evidence_locators']
 else:
  z,=ar['source']['target_evidence']; assert gl=='Crédibilité.' and z['word']==w and z['pos']=='noun' and z['line']==1679607 and z['raw_sha256']=='e456f00048881c73373d77a754e70ba2094bbb4d8095b069d231e16fa41df608' and z['senses']==[{'glosses':[gl]}]; archive=ar['source']
 pp=json.loads(a.execute('select payload from ipm_lexeme where id=?',(le,)).fetchone()[0]); assert not pp['conflicts'] and E(str(pp['IPM'][S][0]))<val==E(str(pp['IPM'][S][1]))
 before=pp['IPM'][S]; zz=pp['IPM'].copy();zz[S]=[float(val)]*2; f,_=recalc(src,zz)
 for _,z in pp['legacy_F_constraints']:f=intersect(f,z)
 assert pp['F'][0]<f[0]<=f[1]<=pp['F'][1]+1e-10
 proof.append(dict(word=w,language='en',lexeme=le,fixed_binding=[ms,se,fa,mo],archive_gloss=gl,archive_exact_head_witness=archive,
  source=S,source_sha256=AP,source_raw_sha256=pin['raw'],published_xml_sha256=XML,denominator=DEN,source_IPM=zz[S],source_bound_previous=before,
  raw_contributors=R[w],selected_full_literal_counts=selected,excluded_outside_approved_projection=exc,native=h,
  publisher='https://www.merriam-webster.com/dictionary/'+w,scope='verified_lexeme_not_sense',sense_IPM_certified=False,
  current_F=pp['F'],after_F=f))
out=dict(schema='stage643-bnc-exact-sole-literal-lexical-points/1',reference_index=digest(I),pins=pin,proofs=proof)
print(json.dumps(out,ensure_ascii=False,sort_keys=True,separators=(',',':')))
