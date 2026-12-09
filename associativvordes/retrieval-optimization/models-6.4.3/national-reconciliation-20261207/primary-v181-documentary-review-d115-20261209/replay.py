#!/usr/bin/env python3
"""Replay BNC spelling coverage and two full subtitle caps for ANIM."""
import argparse,collections,decimal,gzip,hashlib,html,json,re,sqlite3,sys,unicodedata
from pathlib import Path
from zipfile import ZipFile
from concurrent.futures import ProcessPoolExecutor
p=argparse.ArgumentParser()
for n in ('root','bnc','code','source-lock','source-root','registry','output'):p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
sys.dont_write_bytecode=True
sys.path.insert(0,str(a.code.resolve()))
from automatic_frequency import recalc,load_lock
def dig(x):return hashlib.sha256(x).hexdigest()
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
pins={'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad',
      'source_lock':'d1a0777c5318b35992b60413cf43de203e3f1b7b709b1f3d5e7c5ca769cdee79'}
bncpins={'edition.zip':'5e803cc76ac2cf89260688ec93f60c6a0389ea08a5aea427057acad0c30901f5',
         'bnc-clean2.num':'5d6e12ca8cb5c298cc2c9fcb20348a3b626b65c3e7f20f5b45d2fb74a40de28e',
         'en_lookup.gz':'8b5c845960584fdf72291e4f70f0a5e4401568492f4e090c013eec00d67bda05'}
srcpins={'2016':('188448ca157531e54dab4858473eebdd47651eced6da9732444ea3d008e09800',534751689,955213,
                 '6d2a32172ebccfca2bd54a1d7ad110d1aa864a5e3ef9aed45398e4c97f521e14'),
          '2018':('7fea67ab954e2c01df6c608c9826e594cf36f8823b3243554f88245fb75dc506',690871569,1656996,
                 '3847f8cffbfd93dd1b210138f1605109925d29f731163f2e13c3ef24933bf2bb')}
for k,v in pins.items():
    if sha(getattr(a,k))!=v:raise ValueError(k)
for k,v in bncpins.items():
    if sha(a.bnc/k)!=v:raise ValueError(k)
assert sha(a.code/'automatic_frequency.py')=='f9c6fef4d829a31c4f2eaae012210fe4844d8ca78d8f8e3a8b744926f2aaee22'
src={i:s for i,s in load_lock(a.source_lock,pins['source_lock']).items() if s['language']=='en'}
assert all(sha(a.source_root/i)==s['sha256'] for i,s in src.items())
lookup=json.loads(gzip.decompress((a.bnc/'en_lookup.gz').read_bytes()))
D=decimal.Decimal; q=D('.000001')
bad=set("0123456789._/@\\\\|=+*#[]{}<>~^$%&;:,!?()\"“”«»"+chr(96))
def valid(w):return bool(w) and len(w)<=45 and w.isalpha() and not any(x in bad for x in w)
def norm(w):return unicodedata.normalize('NFC',w.casefold())
wanted={'anime','animes','animé','animés'}
bnc_sid='en/bnc-clean2.lemmatized_spacy_ipm6.json'
web_sid='en/sorted.uk.lemma.unigrams.cleaned_recommended_min100_ipm6.json'
def readrows(path):
    return {w:[k,v] for k,r in json.loads(path.read_bytes(),parse_float=D).items() for w,v in r.items() if norm(w) in wanted}
def subtitle(y):
    f=a.root/f'en-{y}.txt';pin,den_expected,rows_expected,hash_expected=srcpins[y]
    if sha(f)!=pin:raise ValueError(y)
    cs=collections.Counter();loc=collections.defaultdict(list); rawforms=collections.defaultdict(list)
    with f.open('rb') as fd:
        for i,b in enumerate(fd,1):
            o,n=b.decode('utf8',errors='ignore').strip().rsplit(maxsplit=1)
            w=o.lower().strip();n=int(n)
            if norm(w) in wanted:rawforms[norm(w)].append([i,o,n])
            if not valid(w):continue
            u=lookup.get(w) or w
            if isinstance(u,(list,tuple)):u=u[0] if u else w
            u=str(u).lower().strip()
            if not valid(u):u=w
            cs[u]+=n
            if norm(u) in wanted:loc[u].append([i,o,n])
            if norm(w) in wanted and norm(u) not in wanted:raise ValueError('raw target escaped tested buckets')
    den=sum(cs.values());assert i==rows_expected and den==den_expected
    fresh={str(r):{w:float((D(n)*1_000_000/den).quantize(q,rounding=decimal.ROUND_HALF_UP))} for r,(w,n) in enumerate(sorted(cs.items(),key=lambda kv:(-kv[1],kv[0])),1)}
    psha=dig(json.dumps(fresh,ensure_ascii=False,separators=(',',':')).encode());assert psha==hash_expected
    base={w:D(str(v)) for row in fresh.values() for w,v in row.items() if norm(w) in wanted}
    sid=f'en/hermit_{y}_en_full_lemmatized_ipm6_spacy_lookup_cleaned_v8.json'
    app=readrows(a.source_root/sid)
    assert set(app)<=set(base) and all(base[w]==v[1] for w,v in app.items())
    n=sum(cs[w] for w in loc)
    upper=max(sum(x[1] for x in app.values()),(D(n)*1_000_000/den).quantize(q,rounding=decimal.ROUND_UP))
    return sid,dict(denominator=den,replayed_full_hash=psha,bucket_union_tokens=n,source_IPM_upper=str(upper),
                    records={w:[v[0],str(v[1])] for w,v in app.items()},historical_rows_filtered_out={w:str(v) for w,v in base.items() if w not in app},contributors=loc,raw_forms=rawforms)
def bnc():
    pre={norm(w) for w,v in lookup.items() if isinstance(v,str) and norm(v) in wanted}|wanted
    hits=[]
    with (a.bnc/'bnc-clean2.num').open(encoding='utf8') as f:
        for i,line in enumerate(f,1):
            token,num,*_=line.split()
            if norm(token) in pre:hits.append([i,token,int(num)])
    assert i==109083 and not hits
    # Every tested NFC spelling begins with ASCII anim; also include word
    # tokens containing XML entities, which may encode the same letters.
    tag=re.compile(rb'<w\b[^>]*>\s*(anim[^<\s]*|[^<\s]*&[^<\s]*)\s*</w>',re.I)
    manifest=[];occ=[]
    with ZipFile(a.bnc/'edition.zip') as z:
        names=sorted(x for x in z.namelist() if re.fullmatch(r'download/Texts/[^/]+/[^/]+/[^/]+\.xml',x))
        assert len(names)==4049
        for n in names:
            blob=z.read(n);manifest.append([n,dig(blob)])
            for m in tag.finditer(blob):
                s=norm(html.unescape(m[1].decode('utf-8')).strip())
                if s in wanted:occ.append([n,s,m.start()])
    assert not occ and not readrows(a.source_root/bnc_sid)
    return dict(word_forms=sorted(wanted),checks=['all original legacy unigram rows','all official XML document word tokens','approved BNC published rows'],
        archive_docs=len(manifest),docs_hash=dig((canon(manifest)+'\n').encode()),legacy_rows=i,target_and_lookup_preimages=sorted(pre),
        raw_loci=hits,xml_loci=occ,upper_for_exhaustive_named_spellings_only=0)
with ProcessPoolExecutor(max_workers=2) as ex:
    fs=[ex.submit(subtitle,y) for y in ('2016','2018')]
    fbnc=ex.submit(bnc)
    subs=dict(f.result() for f in fs); bncres=fbnc.result()
reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
key='stage643:model:anim:en:-ation:process'
payload,=reg.execute('select payload from model where id=?',(key,)).fetchone()
ref=json.loads(payload)['working_representative']
assert ref['scope']=='et11:membership:1780' and ref['F'][0]==18.27309786521749
wa=reg.execute('select ipm_lower,ipm_upper,evidence from ipm_lexeme_source where lexeme_id=? and source_id=?',('et11:lexeme:1780',web_sid)).fetchone()
assert wa[0]==wa[1]==21.841922 and json.loads(wa[2])['proofs'][0]['scope']=='verified_lexeme_not_sense'
reg.close()
obs={sid:[0,None] for sid in src}
for sid,x in subs.items():obs[sid]=[0,float(x['source_IPM_upper'])]
obs[bnc_sid]=[0,0]
def case(w):return recalc(src,{**obs,web_sid:[0,w]})[0]
F_unknown=case(None); f_approx=case(4.033048)
lo=0;hi=100
for _ in range(90):
    m=(lo+hi)/2
    if case(m)[1]<ref['F'][0]:lo=m
    else:hi=m
threshold=float(D(str(lo)).quantize(q,rounding=decimal.ROUND_DOWN))
assert case(threshold)[1]<ref['F'][0] and F_unknown[1]>=ref['F'][0]
out={'schema':'stage643-national-anime-model-comparison-no-transfer/1','pins':pins,'bnc_pins':bncpins,
 'historical_subtitle_inputs':srcpins,'bnc_coverage':bncres,'subtitle_bounds':subs,
 'source_scope':'named spellings in these corpora only; no overall frequency zero',
 'exact_documentary_records':[[9714,0],[9714,1]],'unresolved_generic_not_promoted':[9714,2],
 'incumbent':ref,'incumbent_model_payload_sha256':dig(payload.encode()),'incumbent_frequency_scope':'lexeme not sense',
 'F_outer_with_web_unbounded':F_unknown,'F_if_web_cap_were_single_published_row':f_approx,
 'required_proved_web_IPM_upper_for_strict_lexeme_comparison_at_most':threshold,
 'observed_web_variant_rows':{w:[x[0],str(x[1])] for w,x in readrows(a.source_root/web_sid).items()},
 'web_upper_not_certified':True,'strict_dominance_proved':False,'canonical_changes':False,'counted_acceptance_delta':0}
a.output.write_bytes((canon(out)+'\n').encode())
print(F_unknown,f_approx,threshold)
