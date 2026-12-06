"""Read-only CORPES prioritization only (never corpus or membership mutation).
Usage: PYTHONPATH=<models-6.4.3> python -B SCRIPT CHECKPOINT LEDGER OUT_JSON_GZ
Optional --native --global-es add a single streaming two-carrier check to all priorities.
Every surviving lexeme still requires review of exact DLE same-POS lexical/semantic identity.
"""
import argparse,collections,concurrent.futures,gzip,hashlib,json,re,sqlite3
from pathlib import Path
from automatic_frequency import recalc,intersect
SOURCE='es/corpes_xxi.lemma.cleaned_ipm6.json'
LEDGER_SHA='91166ccb68bafe84e21d080d0d0e408781c69fb773f2ef389ca09299dc401ecc'
EDITION_SHA={'es':'206001cbdfc783cf4076789366e2c0cb27860da739ddfcc0189c4c878b189da1','en':'b25cd18584e510c516e4c9afac42a87e5acfd6bc1a13ea96a94057899521a427'}
POS={'A':'adj','N':'noun','V':'verb','R':'adv'}
def rows(f):
    with gzip.open(f,'rt') as fp:
        yield from map(json.loads,fp)
def sha(f):
    with open(f,'rb') as h: return hashlib.file_digest(h,'sha256').hexdigest()
def scan(ed,p,wanted):
    out={}
    source=sha(p); assert source==EDITION_SHA[ed]
    # Do not assume top-level key order. Parse every matching candidate row,
    # then compare the top-level word; nested mentions are never accepted.
    ws=re.compile(rb'"word":\s*"([^"]+)"')
    forms={q.encode('utf-8') for q in wanted}
    with gzip.open(p,'rb') as f:
        for i,raw in enumerate(f,1):
            if not any(x.group(1) in forms for x in ws.finditer(raw)): continue
            d=json.loads(raw); w=d.get('word'); pos=d.get('pos')
            if w not in wanted or d.get('lang_code')!='es':
                continue
            ls=[dict(slot=j,gloss=s['glosses']) for j,s in enumerate(d.get('senses',[])) if s.get('glosses') and not s.get('form_of') and not s.get('alt_of')]
            if ls:
                out.setdefault(w,[]).append(dict(edition=ed,line=i,word=w,pos=pos,exact_slots=ls,raw_sha256=hashlib.sha256(raw).hexdigest(),source_sha256=source))
    return ed,out
def run(b,z,native=None,global_es=None):
    idx=b/'index.sqlite'; c=sqlite3.connect(f'file:{idx.resolve()}?mode=ro',uri=True)
    src={i:json.loads(p)['lock'] for i,p in c.execute("select id,payload from ipm_source where language='es'")}
    ledger_raw=gzip.decompress(z.read_bytes()); assert hashlib.sha256(ledger_raw).hexdigest()==LEDGER_SHA
    ledger={x['lexeme_id']:x for x in map(json.loads,ledger_raw.splitlines()) if x['positive_lemma_POS_ipm']}
    receipt=json.loads((b/'rank/receipt.json').read_text())
    index_sha=sha(idx)
    if receipt['inputs']['index']!=index_sha or receipt['output_sha256']['model-audit.jsonl.gz']!=sha(b/'rank/model-audit.jsonl.gz'):
        raise ValueError('rank and checkpoint proof do not match')
    ranking={x['model']:x for x in rows(b/'rank/model-audit.jsonl.gz') if x['language']=='es'}
    rank_by_lexeme=collections.defaultdict(list)
    for rr in ranking.values():
        for lid in rr['documented_lexemes']:
            rank_by_lexeme[lid].append(rr)
    current_intervals={
        lid:(lower,upper,bool(json.loads(data)['typed_frequency']))
        for lid,lower,upper,data in c.execute("select id,F_lower,F_upper,payload from ipm_lexeme where language='es'")
    }
    bs=collections.defaultdict(list); mi=collections.defaultdict(list); words=collections.defaultdict(list)
    for t in c.execute('SELECT m.id,m.sense_id,m.family,b.model_id,b.F_lower,b.F_upper,m.lexeme_id FROM membership m JOIN binding b ON m.id=b.membership_id WHERE m.language="es"'):
        bs[t[-1]].append(t[:-1]); mi[t[3]].append((t[-1],t[4],t[5]))
    for i,w in c.execute("select id,word from ipm_lexeme where language='es'"): words[w].append(i)
    protected={x for (x,) in c.execute('SELECT scope FROM owner_model_resolution UNION SELECT id FROM residual WHERE protected=1')}
    states=collections.Counter();out=[]
    for i,w,p,l,h,sc in c.execute('select l.id,l.word,l.payload,l.F_lower,l.F_upper,s.state from ipm_lexeme l join ipm_lexeme_source s on s.lexeme_id=l.id where l.language="es" and s.source_id=?',(SOURCE,)):
        if i not in ledger:continue
        if sc=='verified_point':states['already_verified']+=1; continue
        if words[w]!=[i]:states['same_spelling']+=1;continue
        if len(bs[i])!=1: states['non_single_binding']+=1; continue
        x=ledger[i]; scope,sense,fam,model,_,_=bs[i][0];v=json.loads(p)
        if scope in protected:states['protected']+=1;continue
        if (x['sense_id'],x['family'],x['word']) != (sense,fam,w):states['mismatch']+=1; continue
        ipm=float(x['positive_lemma_POS_ipm']);v['IPM'][SOURCE]=intersect(v['IPM'][SOURCE],(ipm,ipm))
        if v['IPM'][SOURCE] is None:states['contradiction']+=1;continue
        F=recalc(src,v['IPM'])[0]
        for _,z in v['legacy_F_constraints']:
            if F is not None: F=intersect(F,z)
        if F is None or v['conflicts']:states['freq conflict']+=1;continue
        if F[0]<=l+1e-10 and F[1]>=h-1e-10:states['no interval improvement']+=1;continue
        ra=ranking.get(model,{}); comp=mi[model]; exclmax=max((k[2] for k in comp if k[0]!=i),default=0)
        # Counterfactual triage only: evaluate strict comparisons if this
        # exact lexical point were later approved. Do not treat it as data.
        strict_inc=collections.Counter()
        for rr in rank_by_lexeme[i]:
            from model_frequency_proof_gate import select
            model_id=rr['model']; old_floor=rr['finite_F'][0]
            floor=max(old_floor,F[0])
            strict_inc['archive']+=sum(not proven and hi<floor for _,hi,proven in rr['residual'])
            strict_inc['named_outside']+=sum(hi<floor for _,hi in rr['outside_open'])
            strict_inc['other_recorded']+=sum(hi<floor for _,_,hi in rr['prior_open'])
            evidence=[]
            for lid in rr['documented_lexemes']:
                current=current_intervals.get(lid,(0,100,False))
                lo,hi,typed=(*F,True) if lid==i else current
                evidence.append(dict(scope=lid,lexeme=lid,model=model_id,F=(lo,hi),confirmed_membership=True,
                    first_component_proven=True,exact_lexeme_frequency=typed,excluded=False))
            winner=select(model_id,evidence,True)['representative_lexeme']
            if winner and not rr['admitted_finite_winner'] and all(hi<floor for _,hi,_ in rr['residual']):
                strict_inc['admitted_leaders']+=1
        out.append(dict(strict_counterfactual=dict(strict_inc),word=w,id=i,scope=scope,sense=sense,family=fam,model=model,old=[l,h],F=F,typed=v['typed_frequency'],ipm=ipm,raw_pos=x['grammatical_code'],loci=x['exact_POS_loci'],competitors=len(comp),rank_open=len(ra.get('representative_open_scopes',[])),prior_open=ra.get('prior_open'),new_strict_inside_model=F[0]>exclmax>=l,old_winner=ra.get('admitted_finite_winner'),old_period=ra.get('finite_F'),source_lock=src[SOURCE]['sha256']))
    out.sort(key=lambda x:(x['strict_counterfactual'].get('admitted_leaders',0),
      x['strict_counterfactual'].get('archive',0),x['strict_counterfactual'].get('named_outside',0),
      x['strict_counterfactual'].get('other_recorded',0),x['new_strict_inside_model'],x['old_winner'] is None,
      x['F'][0]-x['old'][0],x['old'][1]-x['F'][1],x['id']),reverse=True)
    if native and global_es:
        wanted={x['word'] for x in out}
        with concurrent.futures.ThreadPoolExecutor(2) as ex: hh=dict(ex.map(lambda t:scan(*t),[('es',native,wanted),('en',global_es,wanted)]))
        for x in out:
            w=x['word'];pos=POS.get(x['raw_pos']); hc={ed:[h for h in hs.get(w,[]) if h['pos']==pos] for ed,hs in hh.items()}
            x['frozen_heads']=hc
            x['carrier_status']='both_hold_single_POS_head_editorial_review_required' if all(len(l)==1 for l in hc.values()) else 'blocked_frozen_carrier_absent_or_multiple_same_POS'
    return dict(state='machine triage, NOT approval',checkpoint=b.name,index_sha256=index_sha,ledger=LEDGER_SHA,total=len(out),filters=dict(states),remaining=out)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('checkpoint',type=Path);p.add_argument('ledger',type=Path);p.add_argument('out',type=Path);p.add_argument('--native',type=Path);p.add_argument('--global-es',type=Path)
    a=p.parse_args()
    if bool(a.native)!=bool(a.global_es): p.error('--native and --global-es must be specified together')
    out=run(a.checkpoint,a.ledger,a.native,a.global_es)
    a.out.write_bytes(gzip.compress((json.dumps(out,ensure_ascii=False,indent=2,sort_keys=True)+'\n').encode(),mtime=0));print(out['total'],sha(a.out))
