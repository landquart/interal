#!/usr/bin/env python3
"""Lossless surface-count ambiguity ledger for all approved HeRMIT sources.

The candidate inventory consists of source-pinned UniMorph forms, the pinned
lookup analyzer, and every known parse of the Russian dictionary analyzer.
Counts are not allocated to the first reading. A conditional interval is
computed within the enumerated annotation inventory, NOT certified as a
linguistically exhaustive lexeme/sense interval. Unknown readings stay visible.
This is a new experimental annotation of the same original corpora, not nine
additional sources and not a production source replacement.
"""
import argparse,collections as C,decimal,gzip,hashlib,io,json,math,sys,unicodedata,zipfile
from pathlib import Path
from importlib.metadata import version
D=decimal.Decimal;Q=D('.000001')
MANIFEST='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074'
RU_DICT={'words.dawg':'ae4381a9d6e4e636309ac1a242e480a9470a05723f6673d5fcc3fcf293aa8a9e','paradigms.array':'dfc465558f1a2760bbde6fa89f0447a5c93896da429efe658fe2f0638954758b','meta.json':'0c16fa06946dbda7db6df209128004f5edb36f9d8bdf48e5efff6045ec21a2fd'}
POS={'N':'noun','V':'verb','ADJ':'adj','ADV':'adv','PRO':'pron','DET':'det','ADP':'prep','AUX':'verb'}
# The complete count event is a surface record, not a lemma occurrence.
def need(x,m):
    if not x:raise ValueError(m)
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def J(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def norm(w):return unicodedata.normalize('NFC',w).lower()
def valid(w):return bool(w) and w.isalpha() and len(w)<=45
def ipm(n,N,mode=decimal.ROUND_HALF_UP):return str((D(n)*1000000/N).quantize(Q,rounding=mode))
def jsonwrite(p,x):p.write_text(J(x)+'\n',encoding='utf8')
def gzfile(p):
    b=p.open('wb');return b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='')
def um_index(p,lock):
    iso,commit,blob=lock
    h=hashlib.sha1(f'blob {p.stat().st_size}\0'.encode())
    with p.open('rb') as f:
        while b:=f.read(1024*1024):h.update(b)
    need(h.hexdigest()==blob,'UniMorph git blob lock')
    inv=C.defaultdict(set);heads=set();n=bad=0
    with p.open(encoding='utf8') as f:
        for j,line in enumerate(f,1):
            r=line.rstrip('\r\n').split('\t')
            if len(r)!=3:bad+=1;continue
            lemma,form,tag=r;lemma=norm(lemma);form=norm(form);n+=1
            if not (valid(lemma) and valid(form)):continue
            p0=tag.split(';')[0]
            if p0 not in POS:continue
            pos=POS[p0]
            inv[form].add((lemma,pos))
            heads.add((lemma,pos))
    # An attested lemma is itself a possible lexical reading of the string.
    for l,p0 in heads:inv[l].add((l,p0))
    return inv,dict(iso=iso,commit=commit,git_blob_sha=blob,sha256=sha(p),rows=n,other_rows=bad,forms=len(inv),typed_heads=len(heads))
def lookup_index(l,root):
    p=root/f'{l}_lemma_lookup.json.gz'
    with gzip.open(p,'rt',encoding='utf8') as f:x=json.load(f)
    need(isinstance(x,dict),'lookup format')
    out={}
    for w,v in x.items():
        w=norm(w)
        if not valid(w):continue
        vs=[v] if isinstance(v,str) else v if isinstance(v,list) else []
        if not all(isinstance(z,str) for z in vs):continue
        vs={norm(z) for z in vs if valid(norm(z))}
        if vs:out[w]=vs|out.get(w,set())
    return out,dict(sha256=sha(p),rows=len(x),eligible_surface_keys=len(out))
def ru_reader():
    import pymorphy3,pymorphy3_dicts_ru
    need(version('pymorphy3')=='2.0.6' and version('pymorphy3-dicts-ru')=='2.4.417150.4580142','Russian analyzer lock')
    folder=Path(pymorphy3_dicts_ru.get_path())
    need(all(sha(folder/f)==h for f,h in RU_DICT.items()),'dictionary data locks')
    a=pymorphy3.MorphAnalyzer(lang='ru')
    pm={'NOUN':'noun','VERB':'verb','INFN':'verb','ADJF':'adj','ADJS':'adj','COMP':'adj','ADVB':'adv','PRTF':'participle','PRTS':'participle','GRND':'gerund','NPRO':'pron','PRED':'pred','PREP':'prep','CONJ':'conj','PRCL':'particle','INTJ':'interj','NUMR':'num'}
    def read(w):
        result=set()
        for p in a.parse(w):
            l=norm(p.normal_form)
            if p.is_known and valid(l):
                result.add((l,pm.get(str(p.tag.POS),'unknown')))
        return result
    return read,dict(version=version('pymorphy3'),dict_version=version('pymorphy3-dicts-ru'),dict_pins=RU_DICT)
def analyze(a):
    need(sha(a.manifest)==MANIFEST,'original source manifest lock')
    m=json.loads(a.manifest.read_text());lock=json.loads(a.morph_lock.read_text())
    l=a.language;srcs={s:v for s,v in m.items() if '/hermit_' in s and v['language']==l}
    need(len(srcs)==({'en':2,'de':1,'es':2,'fr':1,'it':2,'ru':1}[l]),'approved subtitle roster')
    inv,mu=um_index(a.morph/lock[l][0],lock[l])
    if l=='ru':
        read,lkinfo=ru_reader();lk={}
    else:
        lk,lkinfo=lookup_index(l,a.lookup)
        read=lambda w:set()
    a.out.mkdir(parents=True,exist_ok=False)
    reports=[]
    for s,spec in sorted(srcs.items()):
        raw=a.raw/(Path(s).name+'.raw');app=a.approved/s
        need(sha(raw)==spec['sha256'] and sha(app)==spec['adapted_sha256'],'source hash '+s)
        root=a.out/Path(s).stem;root.mkdir()
        # Preserve source order and original spelling in the surface ledger.
        # All eligible counts are grouped by their *set* of readings.
        # No first-parse allocation, no stemming, no accent stripping.
        groups=C.Counter();unresolved=C.Counter();stats=C.Counter()
        source_count=0;mass=0;den=0
        b,g=gzfile(root/'surface-readings.jsonl.gz')
        with b,g,raw.open('rb') as f:
            for j,line in enumerate(f,1):
                w,c=line.decode('utf8').rstrip('\r\n').rsplit(maxsplit=1);c=int(c);need(c>0,'positive original source count')
                source_count+=1;mass+=c;k=norm(w.strip())
                # For Russian preserve the independently reproduced historical
                # eligibility gate before NFC changes decomposed source forms.
                gate=w.strip().lower() if l=='ru' else k
                if not valid(gate):
                    stats['excluded_rows']+=1;stats['excluded_mass']+=c
                    g.write((J([j,w,c,[],[],'excluded_by_experimental_alpha_gate'])+'\n').encode());continue
                den+=c
                typed=set(inv.get(k,()))|read(k)
                lemmas={x[0] for x in typed}
                lookup=set(lk.get(k,()))
                lemmas.update(lookup)
                # A lookup mapping is only one possible analyzer reading,
                # not a certificate of a unique lexeme or exhaustive coverage.
                # If no analysis exists, retain unknown mass explicitly.
                if not lemmas:
                    state='unresolved_no_attested_analysis';unresolved[k]+=c
                elif len(lemmas)>1:state='ambiguous_lemma_set'
                elif len({p for h,p in typed})>1:state='one_lemma_multiple_POS'
                elif typed:state='one_lemma_typed_inventory'
                else:state='one_lookup_only_candidate'
                stats[state+'_rows']+=1;stats[state+'_mass']+=c
                if lemmas:groups[tuple(sorted(lemmas))]+=c
                g.write((J([j,w,c,[list(z) for z in sorted(typed)],sorted(lookup),state])+'\n').encode())
        need(den>0 and den+stats['excluded_mass']==mass and sum(groups.values())+sum(unresolved.values())==den,'token event conservation')
        if l=='ru':need((source_count,mass,den)==(1423050,154661944,152944432),f'known RU census: {(source_count,mass,den)}')
        if l=='en' and '_2016_' in s:need((source_count,mass)==(955213,534751778),'known EN 2016 census')
        if l=='en' and '_2018_' in s:need((source_count,mass)==(1656996,734777659),'known EN 2018 census')
        lower=C.Counter();upper=C.Counter()
        for group,c in groups.items():
            for lemma in group:upper[lemma]+=c
            if len(group)==1:lower[group[0]]+=c
        need(sum(lower.values())==sum(c for group,c in groups.items() if len(group)==1),'singleton inventory mass')
        # Marginal bounds are coupled by the surface group conservation law.
        # They must not be added as independent token masses across lemmas.
        b,g=gzfile(root/'allocation-groups.jsonl.gz')
        with b,g:
            for group,c in sorted(groups.items()):g.write((J([list(group),c])+'\n').encode())
        old=json.loads(app.read_bytes(),parse_float=D,parse_int=D)
        old_heads={}
        for rank,o in old.items():
            (w,v),=o.items()
            need(w not in old_heads,'unique approved keys')
            old_heads[w]=(rank,v)
        allheads=sorted(set(old_heads)|set(upper))
        b,g=gzfile(root/'conditional-lemma-intervals.jsonl.gz')
        differences=C.Counter();examples=[]
        with b,g:
            for w in allheads:
                lo=lower[w];hi=upper[w];need(0<=lo<=hi<=den,'marginal interval invariants')
                L=ipm(lo,den,decimal.ROUND_FLOOR);U=ipm(hi,den,decimal.ROUND_CEILING)
                prior=old_heads.get(w);status='not_in_approved'
                if prior:
                    v=prior[1]
                    status='old_outside_candidate_inventory_interval' if not D(L)<=v<=D(U) else 'old_inside_candidate_inventory_interval'
                differences[status]+=1
                row=dict(lemma=w,inventory_count_lower=lo,inventory_count_upper=hi,conditional_IPM=[L,U],
                         approved_IPM=str(prior[1]) if prior else None,approved_rank=prior[0] if prior else None,
                         status=status)
                g.write((J(row)+'\n').encode())
                if status=='old_outside_candidate_inventory_interval' and len(examples)<40:examples.append(row)
        jsonwrite(root/'receipt.json',dict(source=s,raw_sha256=spec['sha256'],approved_sha256=spec['adapted_sha256'],
            original_rows=source_count,original_mass=mass,experimental_eligible_denominator=den,
            approved_rows=len(old_heads),annotated_candidate_heads=len(upper),unresolved_eligible_mass=sum(unresolved.values()),
            allocation_group_count=len(groups),singleton_inventory_mass=sum(lower.values()),observations=dict(stats),
            comparison=dict(differences),examples=examples,conditional_annotation_inventory_only=True,
            candidate_inventory_exhaustiveness_certified=False,lexical_point_certified=False,sense_IPM_certified=False,
            production_changed=False,global_certified=False,unimorph=mu,analyzer=lkinfo,
            method='retain each surface event once; one allocation among all recorded lemma candidates; no probability split'))
        r=json.loads((root/'receipt.json').read_text());reports.append(r)
        print('SUBTITLE_SOURCE',J({k:v for k,v in r.items() if k not in ('examples','unimorph','analyzer')}),flush=True)
    jsonwrite(a.out/'summary.json',dict(language=l,sources=reports,source_count=len(reports),complete_surface_replay=True,
        complete_lexical_certification=False,production_changed=False))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--language',required=True,choices=('en','de','fr','es','it','ru'))
    for k in ('manifest','morph-lock','morph','lookup','raw','approved','out'):p.add_argument('--'+k,type=Path,required=True)
    analyze(p.parse_args())
