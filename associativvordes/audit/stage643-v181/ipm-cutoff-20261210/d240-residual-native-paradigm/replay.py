#!/usr/bin/env python3
"""All-language residual pass. Use only locked native corpora and explicit
complete recorded paradigms, including irregular forms lacking a common prefix.
No source substitution, cutoff inference from document-filtered lists, or
sense-frequency assignment. All unresolved pairs receive a disposition.
"""
import argparse,collections as C,decimal,gzip,hashlib,importlib.util,io,json,lzma,math,sqlite3,sys,tarfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent/'d235-national-native-bounds'))
from engine_adapter import J,need,sha,apply,RANKS,logical_hash
import reconcile_national as rank
D=decimal.Decimal; Q=D('.000001')
PARENT='359129ba5524137c909d873bfba629460362d0774898446b72e6e9185cbfe0aa'
OLD='stage643_en_bnc_alias_envelopes_d239'
LEDGER='stage643_ipm_residual_native_paradigm_d240'
REV='d240-native-explicit-recorded-form-union'
U=H.parent.parent.parent/'experimental-index/ipm-recovery-d182-wikiforms/replay.py'
spec=importlib.util.spec_from_file_location('d240_upstream',U)
up=importlib.util.module_from_spec(spec);spec.loader.exec_module(up)
def ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def fold(l,w):
    s=up.key(w)
    return s.replace('ё','е') if l=='ru' else s
def outward(n):return float(D(str(n)).quantize(Q,rounding=decimal.ROUND_CEILING))
def forms(l,scope,morph,wiki):
    """Union exact attested forms, not arbitrary spelling guesses. Each
    identified POS must have a complete recorded paradigm in at least one
    frozen inventory. Add every compatible attested form in both inventories.
    Do not silently drop aliases, variant spellings or unknown POS."""
    if not scope or not scope['positions'] or any(p not in up.MORPH for p in scope['positions']):return None
    allforms=set(scope['words']);witness=[];posmap=up.MORPH
    for w in scope['words']:
        rr=wiki.get((l,up.nfc(w)),[])
        mr=morph.get(up.nfc(w),[])
        for p in scope['positions']:
            a=[r for r in rr if r['pos']==p and not r['form_of']]
            b=[r for r in mr if r[3].split(';')[0]==posmap[p]]
            if not (any(up.wiki_complete(l,p,r['forms']) for r in a) or up.complete(l,posmap[p],b)):return None
            if not a and not b:return None
            for r in a:
                keep=[]
                for x in r['forms']:
                    w0=x.get('form','');t=set(x.get('tags',[]))
                    if not w0 or t&{'romanization','table-tags','inflection-template','class','auxiliary'}:continue
                    if not w0.isalpha():
                        if t&{'variant','alternative','alternative-form','canonical'}:return None
                        if any(c.isspace() for c in w0):continue
                        # Do not strip punctuation from an attested lexical form.
                        return None
                    allforms.add(w0);keep.append([w0,sorted(t)])
                witness.append(dict(artifact=r['artifact'],line=r['line'],sha256=r['sha256'],pos=p,forms=keep))
            for r in b:
                if not r[2].isalpha():return None
                allforms.add(r[2])
            if b:witness.append(dict(unimorph_rows=b,pos=p))
    if not allforms or not all(w.isalpha() for w in allforms):return None
    return dict(forms=sorted(allforms),keys=sorted({fold(l,w) for w in allforms}),witness=witness,
                scope='complete recorded explicit grammatical form union, not exhaustive unrecorded variants')
def approved_all(path,h,keys,l):
    need(sha(path)==h,'approved source hash')
    out=C.defaultdict(list);v=json.loads(path.read_bytes())
    for r,row in v.items():
        if isinstance(row,dict) and len(row)==1:
            w,n=next(iter(row.items()))
        elif isinstance(row,dict) and isinstance(row.get('word'),str):w,n=row['word'],row['ipm']
        else:continue
        if isinstance(n,(int,float)) and math.isfinite(n) and n>=0 and fold(l,w) in keys:out[fold(l,w)].append([r,w,n])
    return out
def surface(s,a,manifest,wanted):
    """Count every positive native surface, with exact census and denominator."""
    out=C.defaultdict(list);mass=0
    def add(i,w,n):
        if fold(manifest[s]['language'],w) in wanted:out[fold(manifest[s]['language'],w)].append([i,w,n])
    if s==up.BNC:
        need(sha(a.bnc)==up.BNC_DOC,'BNC pin')
        prev=None;group=0;first=0
        with lzma.open(a.bnc,'rb') as f:
            for i,line in enumerate(f,1):
                w,n,d=line.split();n=int(n);mass+=n
                if w!=prev:
                    if prev is not None:need(prev<w,'BNC order');add(first,prev.decode(),group)
                    prev=w;first=i;group=0
                group+=n
            if prev is not None:add(first,prev.decode(),group)
        need((i,mass)==(13183627,104778375),'BNC census');den=95796123
    elif s==up.SLR:
        raw=up.raw_member(a.artifacts,manifest[s])
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
            rows=json.load(t.extractfile('es_wordlist.json'))
        for i,(w,n) in enumerate(rows.items(),1):add(i,w,n);mass+=n
        need((i,mass)==(2976458,1030901626),'SLR census');den=972972054
    elif s==up.RUS:
        raw=up.raw_member(a.artifacts,manifest[s]);den=0
        for i,line in enumerate(raw.decode().splitlines(),1):
            w,n=line.strip().rsplit(maxsplit=1);n=int(n);mass+=n;add(i,w,n)
            if w.lower().strip().isalpha() and len(w.lower().strip())<=45:den+=n
        need((i,den,mass)==(1423050,152944432,154661944),'Russian subtitle census')
    else:raise ValueError(s)
    return out,den,dict(rows=i,mass=mass,denominator=den)
def russian_native(s,raw,wanted):
    out=C.defaultdict(list);mass=0
    with lzma.open(io.BytesIO(raw),'rt',encoding='utf8') as f:
        for i,line in enumerate(f,1):
            a=line.rstrip('\r\n').split('\t');w,sep,t=a[0].rpartition('_');n=int(a[1]);mass+=n
            if sep and fold('ru',w) in wanted:out[fold('ru',w)].append([i,w,t,n])
    expect=(55425,66577252,64241339) if s==up.RNC else (493246,1581955656,1464816263)
    need((i,mass)==expect[:2],'Russian document-filtered source census')
    return out,expect[2],dict(rows=i,mass=mass,denominator=expect[2],absence_never_imputed=True)
def run(a):
    parent=json.loads(a.parent.read_text())
    need(parent['physical_sha256']==sha(a.base) and parent['logical_sha256']==PARENT and parent['unknown_after']==2302,'D239 lock')
    need(sha(a.manifest)=='b4991db74c122eace8a6eecf1c565da32a78b61f63a0b5ad5e6ab37cc501b074','manifest lock')
    manifest=json.loads(a.manifest.read_text())
    a.out.mkdir(parents=True,exist_ok=False)
    jobs=C.defaultdict(list);wanted=C.defaultdict(set);disposition=[];patch=[];audits={}
    def hold(q,reason):
        disposition.append(dict(lexeme=q['lexeme'],source=q['source'],language=q['language'],word=q['word'],status=reason))
    with ro(a.base) as c:
        tables={'ipm_lexeme','ipm_lexeme_source','binding','stage643_frequency_replay','stage643_membership_ipm','direct_preferred_model','stage643_current_recorded_pool',*RANKS,OLD,'model'}
        need(logical_hash(c,tables)==PARENT,'D239 logical lock')
        cfg={s:h for s,h in c.execute('SELECT id,sha256 FROM ipm_source')}
        residual=c.execute('SELECT lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE ipm_upper IS NULL ORDER BY lexeme_id,source_id').fetchall()
        need(len(residual)==2302,'residual census')
        for i,s,l,w,lo,hi,pt,st,ev in residual:
            q=dict(lexeme=i,source=s,language=l,word=w,prior=[lo,hi,pt,st])
            if s==up.LEIP:
                hold(q,'approved_Leipzig_transform_unrecovered_D239');continue
            if s not in manifest:
                hold(q,'missing_original_source_lock');continue
            if json.loads(ev).get('conflicts') or pt is not None:
                hold(q,'conflicting_prior_evidence');continue
            ob=c.execute('SELECT payload FROM stage643_ipm_rescan WHERE lexeme_id=? AND source_id=?',(i,s)).fetchall()
            if len(ob)!=1 or json.loads(ob[0][0]).get('source_sha256')!=cfg[s]:
                hold(q,'missing_exact_source_rescan');continue
            scope=up.proper_scope(c,i,l,w)
            if not scope:
                hold(q,'unresolved_canonical_spelling_or_scope');continue
            q['scope']=scope
            jobs[s].append(q);wanted[l].update(up.nfc(x) for x in scope['words'])
        morph,ma=up.read_paradigms(a.morph,json.loads(a.morph_lock.read_text()),wanted)
        wiki,wa=up.read_wiki(a.artifacts,wanted)
        for s,qs in sorted(jobs.items()):
            l=qs[0]['language'];ns=manifest[s]
            need(cfg[s]==ns['adapted_sha256'],'source identity')
            for q in qs:
                q['paradigm']=forms(l,q['scope'],morph[l],wiki)
                q['keys']=sorted({fold(l,w) for w in q['scope']['words']}|set(q['paradigm']['keys'] if q['paradigm'] else []))
            keys=set().union(*(set(q['keys']) for q in qs))
            ap=approved_all(a.approved/s,cfg[s],keys,l)
            if s in {up.BNC,up.SLR,up.RUS}:
                raw,den,info=surface(s,a,manifest,keys)
            elif s in {up.RNC,up.RW}:
                raw,den,info=russian_native(s,up.raw_member(a.artifacts,ns),keys)
            elif s==up.COR:
                heads,parents,frows,invalid,info=up.corpes(up.raw_member(a.artifacts,ns),keys)
                den=184108153
            elif s==up.LIF:
                raw,info=up.lifcach(up.raw_member(a.artifacts,ns),keys);den=451339902
            elif s in {up.LEXIQUE,up.LEXIK,up.DLEX}:
                raw,den,info=up.native_lemma(s,up.raw_member(a.artifacts,ns),keys)
            else:
                for q in qs:hold(q,'no_new_verified_native_route_for_source')
                continue
            audits[s]=info
            for q in qs:
                k=q['keys'];p=q['paradigm'];lo=q['prior'][0]
                ars=sorted({tuple(r):r for w in k for r in ap.get(w,[])}.values())
                av=sum((D(str(r[2])) for r in ars),D(0));proof=None;cap=None
                if s==up.COR:
                    ids=sorted(set().union(*(parents.get(w,set()) for w in k)))
                    if ids and not set(ids)&invalid:
                        rs=[heads[i] for i in ids]
                        cap=max(up.up(sum(r[4] for r in rs),den),outward(av))
                        proof=dict(kind='complete_CORPES_native_form_parent_envelope',rows=rs,matching_forms=[r for w in k for r in frows.get(w,[])])
                    elif not ids and p and q['scope']['bound'] and not q['scope']['source_aliases'] and not ars:
                        cap=0.;proof=dict(kind='complete_CORPES_recorded_paradigm_absence',rows=[],source_annotation_zero_only=True)
                elif s in {up.BNC,up.SLR,up.RUS}:
                    rs=sorted({tuple(r):r for w in k for r in raw.get(w,[])}.values())
                    # Positive native head + complete recorded union required.
                    # Without a recoverable original transform or a closed
                    # paradigm, do not infer a zero or native count transfer.
                    positive=sum(r[2] for r in rs if fold(l,r[1]) in {fold(l,w) for w in q['scope']['words']})
                    if p and positive:
                        mass=sum(r[2] for r in rs)
                        val=max(D(str(up.up(mass,den))),sum((D(str(up.up(r[2],den))) for r in rs),D(0)))
                        cap=outward(val+av+(D(str(up.up(100,den)))*len(p['forms']) if s==up.SLR else 0))
                        proof=dict(kind='positive_complete_recorded_native_form_union',rows=rs,positive_head=positive,native_count=mass)
                else:
                    rs=sorted({tuple(r):r for w in k for r in raw.get(w,[])}.values())
                    if rs:
                        if s==up.LEXIQUE:rs=list({(r[1],r[2]):r for r in rs}.values())
                        cap=max(up.native_value(s,rs,den) if s!=up.LIF else up.up(sum(r[3] for r in rs),den),outward(av))
                        proof=dict(kind='positive_native_recorded_head_all_documented_variants',rows=rs)
                    elif s==up.LIF and p and q['scope']['bound'] and not q['scope']['source_aliases'] and not ars:
                        cap=0.;proof=dict(kind='complete_LIFCACH_recorded_paradigm_absence',rows=[],source_annotation_zero_only=True)
                if cap is None:
                    hold(q,'no_positive_native_qualified_route' if p else 'no_complete_recorded_paradigm_or_native_head');continue
                if cap<lo:
                    hold(q,'proposed_upper_below_existing_lower');continue
                # Do not merge unrelated exact typed entries. A positive
                # entire recorded head gives only a lexical upper; no POS
                # share or target sense probability is inferred.
                proof.update(scope_identity=q['scope'],paradigm=p,keys=k,approved_rows=ars,denominator=den,
                             source_native_recorded_scope_only=True,sense_IPM_certified=False)
                z={k0:q[k0] for k0 in ('lexeme','source','language','word','prior')}
                z.update(new=[lo,cap,None],state=REV,revision=REV,approved_sha256=cfg[s],original_sha256=ns['sha256'],proof=proof)
                patch.append(z);hold(q,'verified_narrowing')
    need(len(disposition)==2302 and len({(z['lexeme'],z['source']) for z in disposition})==2302,'all residuals dispositioned exactly')
    patch.sort(key=lambda z:(z['lexeme'],z['source']))
    (a.out/'disposition.json').write_text(J(disposition)+'\n')
    f=a.out/'bounds.jsonl.gz'
    with f.open('wb') as b,gzip.GzipFile(fileobj=b,mode='wb',mtime=0,filename='') as g:
        for z in patch:g.write((J(z)+'\n').encode())
    audit=dict(base_sha256=sha(a.base),source_manifest_sha256=sha(a.manifest),correction_sha256=sha(f),
        corrections=len(patch),sources={s:dict(changed=n) for s,n in sorted(C.Counter(z['source'] for z in patch).items())},
        source_audits=audits,morphology=ma,wiktextract=wa,dispositions=dict(C.Counter(z['status'] for z in disposition)),complete=False)
    ap=a.out/'source-audit.json';ap.write_text(J(audit)+'\n')
    print('D240_AUDIT',J({k:v for k,v in audit.items() if k not in ('morphology','wiktextract','source_audits')}),flush=True)
    expected={(z['lexeme'],z['source']):z for z in patch}
    def ac(x,m,mp):need(x==audit and m==manifest,'audit lock')
    def rc(z,r,cfg,m,au,db):
        need(z==expected[z['lexeme'],z['source']] and list(r[:4])==z['prior']
             and tuple(r[4:6])==(z['language'],z['word']) and not json.loads(r[-1]).get('conflicts')
             and up.proper_scope(db,z['lexeme'],z['language'],z['word'])==z['proof']['scope_identity'],'prior and canonical scope lock')
    dst=a.out/'D240.sqlite'
    if patch:
        rr=apply(a.base,f,ap,a.manifest,dst,a.out/'source-staging-receipt.json',
            policy=dict(base=sha(a.base),ledger=LEDGER,revision=REV,audit=ac,row=rc))
        need(rr['unknown_upper']==2302-len(patch) and rr['source_points']==12417 and rr['legacy_F_recomputed_without_source_changes']==0,'source-only regression')
        rank.LEDGER=LEDGER;rank.LANG={'en','de','fr','es','it','ru'}
        stats,mirrors,legacy,digest=rank.reconcile_rank_scope(a.base,dst,{z['lexeme'] for z in patch})
    else:
        import shutil
        shutil.copyfile(a.base,dst);stats={};mirrors=0;legacy=[];digest=PARENT
    with ro(dst) as c:
        left=[dict(language=l,source=s,unknown=n) for l,s,n in c.execute('SELECT language,source_id,count(*) FROM ipm_lexeme_source WHERE ipm_upper IS NULL GROUP BY language,source_id ORDER BY language,source_id')]
        need(sum(z['unknown'] for z in left)==2302-len(patch),'residual invariant')
        need(c.execute('pragma integrity_check').fetchall()==[('ok',)] and not c.execute('pragma foreign_key_check').fetchall(),'sqlite validation')
        totals={t:c.execute(f'SELECT count(*) FROM {rank.POOL} WHERE rank_table=? AND json_extract(payload,\'$.strict_recorded_representative\') IS NOT NULL',(t,)).fetchone()[0] for t in RANKS}
    res=dict(physical_sha256=sha(dst),logical_sha256=digest,source_interval_updates=len(patch),unknown_before=2302,unknown_after=2302-len(patch),
        by_language=dict(C.Counter(z['language'] for z in patch)),rank_status=stats,scoped_winner_totals=totals,model_mirrors=mirrors,
        legacy_mirrors=legacy,complete=False,global_certified=False,production_changed=False,integrity_check='ok',foreign_key_check='ok',
        dispositions=audit['dispositions'],remaining=left)
    (a.out/'parent.json').write_text(J(res)+'\n')
    print('D240_SUMMARY',J(res),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','approved','artifacts','morph','morph-lock','bnc','out'):p.add_argument('--'+k,type=Path,required=True)
    run(p.parse_args())
