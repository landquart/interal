#!/usr/bin/env python3
"""D233: source-locked BNC canonical lexical envelopes, never sense IPM.

Reuses the D230 corpus/denominator and conservative form-envelope method.
Only positive native head observations with archived form/alias coverage are
eligible. The output is a checked proposal ledger; unknowns stay unknown.
"""
import argparse, collections, gzip, hashlib, json, lzma, math, sqlite3, sys, unicodedata
from decimal import Decimal as D, ROUND_CEILING
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from apply_bounds import J,need,sha,recalc,RANKS,logical_hash
SRC='en/bnc-clean2.lemmatized_spacy_ipm6.json'
APP='2691268ec8a894bbcd6409a71a042e6ae5341b0f775272b321f47d69c4a49d1f'
RAW='c1d7352198fdd0fb319b18218ba2796ed57605d2b6142d98a0301d74e6af3040'
LEX='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
PARENT='13b300093b9053bc5a1b59b9777227abb318ba5b6fb168cb2c4cbcac1a3d4184'
DEN=95796123
POOL='stage643_current_recorded_pool'
LEDGER='stage643_bnc_canonical_envelopes_d233'
def norm(s):return unicodedata.normalize('NFC',s).casefold()
def key(s):return ''.join(c for c in unicodedata.normalize('NFKD',s.casefold()) if c.isalpha())
def outer(n):return float(D(str(n)).quantize(D('0.000001'),rounding=ROUND_CEILING))
def open_ro(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def get(c,table,col,k):
    rs=c.execute(f'SELECT payload FROM {table} WHERE {col}=?',(k,)).fetchall()
    need(len(rs)==1,'unique payload '+table)
    return json.loads(rs[0][0])
def pairs(c):
    return [dict(lexeme=i,word=w,prior=[lo,hi,pt,st],evidence=json.loads(e))
        for i,w,lo,hi,pt,st,e in c.execute(
            'SELECT lexeme_id,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence FROM ipm_lexeme_source WHERE source_id=? AND ipm_upper IS NULL ORDER BY lexeme_id',(SRC,))]
def roster(c):
    return {s:dict(category=t) for s,t in c.execute("SELECT id,category FROM ipm_source WHERE language='en' AND available=1")}
def lex_records(path,wanted):
    out=collections.defaultdict(list)
    with gzip.open(path,'rb') as f:
        for i,b in enumerate(f,1):
            z=json.loads(b); n=norm(z.get('word',''))
            if z.get('lang_code')!='en' or n not in wanted:continue
            senses=z.get('senses',[])
            aliases=sorted({a['word'] for q in senses for a in ((q.get('alt_of') or [])+(q.get('form_of') or [])) if isinstance(a,dict) and a.get('word')})
            out[n].append(dict(line=i,sha256=hashlib.sha256(b).hexdigest(),word=z['word'],pos=z.get('pos'),
                forms=sorted({a['form'] for a in z.get('forms',[]) if isinstance(a.get('form'),str)}),
                aliases=aliases,primary=any(not(q.get('alt_of') or q.get('form_of')) for q in senses)))
    need(i==1499161,'English archived dictionary census')
    return out
def envelope(w,heads):
    # The envelope is deliberately broad. Do not assign arbitrary roots or
    # infer associations: stems are used only as a corpus counting superset.
    if not heads or not any(h['primary'] for h in heads):return None
    if any(h['aliases'] for h in heads):return None
    all_forms={key(w)}|{key(v) for h in heads for v in h['forms']}
    if '' in all_forms:return None
    k=key(w)
    # Native positive head and every archived spelling must be inside one
    # envelope, as in D230. Withhold irregular or uncovered variants.
    for stem in (k,k[:-1],k[:-2]):
        if len(stem)>=4 and all(stem in v for v in all_forms):return stem
    return None
def scan_native(path,stems):
    hits={s:collections.Counter() for s in stems}
    lengths=sorted(set(map(len,stems)))
    def match(w):
        return {w[j:j+n] for n in lengths for j in range(len(w)-n+1)} & stems
    ntypes=mass=0;prev=None;acc=0;typ=None
    def add(t,c):
        if t is None:return
        w=t.decode()
        for s in match(key(w)):hits[s][w]+=c
    with lzma.open(path,'rb') as f:
        for i,b in enumerate(f,1):
            typ,n,doc=b.split();n=int(n);int(doc);mass+=n
            if typ!=prev:
                need(prev is None or prev<typ,'native form order')
                add(prev,acc);prev=typ;acc=0;ntypes+=1
            acc+=n
    add(prev,acc)
    need((i,ntypes,mass)==(13183627,363828,104778375),'BNC native corpus census')
    return hits
def approved_masses(path,stems):
    rows=json.loads(path.read_text())
    lengths=sorted(set(map(len,stems)));out={s:D(0) for s in stems}
    for block in rows.values():
        for w,v in block.items():
            w=key(w)
            for s in ({w[j:j+n] for n in lengths for j in range(len(w)-n+1)}&stems):out[s]+=D(str(v))
    return out
def make_proof(base,parent,raw,lex,approved):
    p=json.loads(parent.read_text())
    need(p['physical_sha256']==sha(base) and p['logical_sha256']==PARENT,'D232 parent checksum')
    need((sha(raw),sha(lex),sha(approved))==(RAW,LEX,APP),'original source hashes')
    with open_ro(base) as c:
        need(logical_hash(c,{POOL,*RANKS,'stage643_exact_en_external_bnc_caps_d232'})==PARENT,'D232 logical checkpoint')
        s,=c.execute('SELECT sha256 FROM ipm_source WHERE id=? AND available=1',(SRC,)).fetchone()
        need(s==APP,'approved BNC source identity')
        pp=pairs(c);cfg=roster(c)
        wanted={norm(r['word']) for r in pp if r['word'].isalpha() and len(key(r['word']))>=4 and not r['evidence'].get('conflicts')}
        entries=lex_records(lex,wanted)
        shapes={w:envelope(w,entries[w]) for w in sorted(wanted)}
        stems={s for s in shapes.values() if s}
        native=scan_native(raw,stems);ap=approved_masses(approved,stems)
        proposals=[];held=collections.Counter()
        for r in pp:
            i,w=r['lexeme'],r['word'];n=norm(w);s=shapes.get(n)
            if r['evidence'].get('conflicts') or not s:
                held['unverified_head_or_variant_envelope']+=1;continue
            h=native[s];exact=sum(v for k,v in h.items() if key(k)==key(w))
            if not exact:
                held['no_positive_native_head']+=1;continue
            high=max(outer(D(sum(h.values()))*D(1000000)/D(DEN)),outer(ap[s]))
            lo,hi,pt,st=r['prior']
            if hi is not None or pt is not None or high<lo or not math.isfinite(high):
                held['incompatible_previous_interval']+=1;continue
            before={k:[a,b] for k,a,b in c.execute('SELECT source_id,ipm_lower,ipm_upper FROM ipm_lexeme_source WHERE lexeme_id=?',(i,))}
            if set(before)!=set(cfg):held['source_roster_mismatch']+=1;continue
            x=get(c,'ipm_lexeme','id',i);y=get(c,'stage643_frequency_replay','lexeme_id',i)
            oldF,_=recalc(cfg,before)
            if x.get('conflicts') or y.get('conflicts') or any(z.get('IPM')!=before or z.get('F')!=oldF for z in (x,y)):
                held['existing_frequency_or_evidence_conflict']+=1;continue
            after=dict(before);after[SRC]=[lo,high];F,cats=recalc(cfg,after)
            need(F[0]==oldF[0] and F[1]<=oldF[1],'upper-only narrowing')
            proposals.append(dict(lexeme=i,word=w,source=SRC,prior=r['prior'],new=[lo,high,None],
                source_before=before,source_after=after,old_F=oldF,new_F=F,categories=cats,
                source_pattern=s,positive_exact_count=exact,native_wordforms=dict(h),
                native_envelope_count=sum(h.values()),approved_envelope_IPM=outer(ap[s]),
                dictionary_rows=entries[n],denominator=DEN,source_sha256=APP,original_sha256=RAW,
                dictionary_sha256=LEX,sense_IPM_certified=False))
        return dict(parent_sha256=sha(base),parent_logical_sha256=PARENT,source=SRC,
            scanned_unknown_pairs=len(pp),proposals=proposals,withheld=dict(held),
            lexical_point_IPM_added=0,sense_IPM_certified=False,production_changed=False,
            complete=False,global_certified=False)
def self_test():
    assert envelope('animation',[dict(primary=True,aliases=[],forms=['animations'])])=='animation'
    assert envelope('capacity',[dict(primary=True,aliases=[],forms=['capacities'])])=='capacit'
    assert envelope('go',[dict(primary=True,aliases=[],forms=['went'])]) is None
    assert envelope('colour',[dict(primary=True,aliases=['color'],forms=[])]) is None
    assert envelope('test',[dict(primary=False,aliases=[],forms=[])]) is None
    assert outer(D('0.00000001'))==0.000001
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--self-test',action='store_true')
    a.add_argument('paths',nargs='*',type=Path);q=a.parse_args()
    if q.self_test:self_test()
    else:
        need(len(q.paths)==6,'base parent raw dictionary approved output')
        *args,out=q.paths
        result=make_proof(*args)
        with out.open('x') as f:f.write(J(result)+'\n')
        print(J({k:v if k!='proposals' else len(v) for k,v in result.items()}))
