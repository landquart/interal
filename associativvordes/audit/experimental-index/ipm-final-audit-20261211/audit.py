#!/usr/bin/env python3
"""Final source-lock audit of D344; do not impute unknown frequencies.

Quantify uncertainty from the unresolved source pairs separately from all
other interval uncertainties. Export machine-readable acquisition requests.
Alternative publisher files are diagnostic only. This is not a new database
revision and does not claim completion when essential evidence is missing.
"""
import argparse,collections as C,csv,gzip,hashlib,io,json,math,sqlite3,sys,unicodedata,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent
sys.path.insert(0,str(H.parent.parent/'stage643-v181/ipm-cutoff-20261210/d235-national-native-bounds'))
from engine_adapter import J,need,sha,recalc,documented,RANKS
BASE='8c89e2dd56e2225c13cf1b8cca276b981e0744f64baf72e15654b1b557612905'
MAN='4c68acc9656a41fb7ef569f5229bf8ba9b877d030074dd01939d4ea895c57c76'
LEDGER='d1972b12ccf40d8aa689a221ee81bd5fd5fdd64c113586964374fbd0d4306502'
PARENT='b5207cef43ca27982f674ea877dfd2d4ed8a57cba922c4d2f07bdab4adc31d3a'
LX='fr/lexique383.livres.lemma.cleaned_ipm6.json'
LK='fr/lexik.wikipedia.lemma.cleaned_ipm6.json'
RNC='ru/rnc-orig.out.lpos-clean2-biwt.cleaned_ipm6.json'
RW='ru/ruwac.out.gz.lpos-clean2-biwt.cleaned_recommended_min100_ipm6.json'
EXPECTED={LX:106,LK:5,RNC:620,RW:5}
REQUEST={
 LX:dict(publisher='Lexique / Boris New and Christophe Pallier',public_page='https://www.lexique.org/',requirement='Unfiltered exact 218-novel Frantext selection used in Lexique3; per-form and per-lemma/POS counts, corpus denominator and tokenization/tagging version, or the exact work IDs and licensed access. Do not supply the different 31.39m-item Frantext 2000 aggregate or Lexique4 subtitle counts.'),
 LK:dict(publisher='Lectura / LeXiK',public_page='https://lexique.lectura.world/lexik/telechargement',requirement='LeXiK 1.0, base 1.2.4 (2026-10-15); Wikipedia corpus 2026-06-01. Supply complete native surface counts for all documented inflections, case and normalization conventions, and exact corpus token denominator. Missing analysis share must remain unknown unless supported.'),
 RNC:dict(publisher='Serge Sharoff',public_page='https://ssharoff.github.io/frqc/',requirement='Exact historical RNC edition used to create rnc-orig.out.lpos-clean2-biwt.tsv.xz. Supply pre-document-filter lemma/POS raw counts or document-level frequencies including the excluded heads; original corpus denominator and annotation code. The classic 2009 RNC list is not an established identical count vector.'),
 RW:dict(publisher='Serge Sharoff',public_page='https://ssharoff.github.io/frqc/',requirement='Exact historical ruWaC edition used for ruwac.out.gz.lpos-clean2-biwt.tsv.xz. Supply pre-document-filter lemma/POS raw counts and token denominator, plus phrase counts or conservative documented component counts where relevant.')
}
def wj(p,z):p.write_text(J(z)+'\n',encoding='utf8')
def wjsonl(p,zs):
    with p.open('w',encoding='utf8') as f:
        for z in zs:f.write(J(z)+'\n')
def norm(w):return unicodedata.normalize('NFC',w).casefold().replace('’',"'")
def plain(w):return ''.join(c for c in unicodedata.normalize('NFKD',norm(w).replace('œ','oe').replace('æ','ae')) if not unicodedata.combining(c))
def same(a,b):return abs(a-b)<=1e-10
def native_special(a,rows):
    p=a.inputs/'lexik_formes_speciaux.tsv.gz'
    if not p.is_file():return dict(available=False)
    pin=sha(p);need(pin.startswith('b19c7a6550c0c567'),'same-release LeXiK special form archive')
    checks=(a.inputs/'lexik-checksums.sha256').read_text()
    need(any(x.split()[0]==pin and x.split()[-1].lstrip('*./')==p.name for x in checks.splitlines() if x.split()),'publisher SHA256 match')
    targets={}
    for x in rows:
        if x['source']!=LK:continue
        obs=x.get('native_observation') or {};forms=obs.get('missing_recorded_forms',[])
        for w in set(forms+[x['word']]):targets.setdefault(plain(w),set()).add(x['word'])
    hits=C.defaultdict(list);n=0
    with gzip.open(p,'rt',encoding='utf-8-sig',newline='') as f:
        rd=csv.DictReader(f,delimiter='\t',quoting=csv.QUOTE_NONE)
        need('ortho' in rd.fieldnames,'native field')
        for line,r in enumerate(rd,2):
            n+=1
            for w in targets.get(plain(r['ortho']),()):hits[w].append(dict(line=line,record=r))
    return dict(available=True,sha256=pin,rows=n,target_words=sorted(set.union(*targets.values())),native_matches=dict(hits),scope='special forms only; no lexical head, lemma or sense assignment')
def lexique4(a,rows):
    p=a.inputs/'Lexique415.zip'
    if not p.is_file():return dict(available=False)
    with zipfile.ZipFile(p) as z:
        ns=[n for n in z.namelist() if not n.startswith('__MACOSX/') and n.lower().endswith(('.tsv','.txt','.csv'))]
        tables=[]
        for n in ns:
            with z.open(n) as f:
                line=f.readline().decode('utf-8-sig',errors='replace').strip()
                fields=line.split('\t')
                if len(fields)<2:fields=line.split(';')
                if len(fields)<2:fields=line.split(',')
                tables.append(dict(member=n,fields=fields,contains_book_freq_fields=any('livre' in k.lower() or 'frantext' in k.lower() for k in fields)))
    return dict(available=True,sha256=sha(p),tables=tables,source_identity_certified=False,source_replacement_authorized=False,
        note='Lexique4 is based on a new subtitle corpus; column names alone do not prove same historical book frequencies.')
def main(a):
    need(sha(a.base)==BASE and sha(a.manifest)==MAN and sha(a.ledger)==LEDGER,'D344 byte locks')
    p=json.loads(a.parent.read_text());m=json.loads(a.manifest.read_text())
    need(p['checkpoint']=='D344' and p['physical_sha256']==BASE and p['logical_sha256']==PARENT,'D344 identity')
    with gzip.open(a.ledger,'rt',encoding='utf8') as f:rows=[json.loads(line) for line in f]
    holds={(x['lexeme'],x['source']):x for x in rows}
    need(len(holds)==len(rows)==736 and C.Counter(x['source'] for x in rows)==EXPECTED,'residual source roster')
    a.out.mkdir(parents=True,exist_ok=False)
    per_source={};lexdata={};effects=[];rankrows=[];requests=C.defaultdict(list)
    with sqlite3.connect(a.base.resolve().as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        need(db.execute('pragma integrity_check').fetchall()==[('ok',)] and not db.execute('pragma foreign_key_check').fetchall(),'sqlite integrity')
        cfg={s:dict(language=l,category=k,sha256=h) for s,l,k,h in db.execute('select id,language,category,sha256 from ipm_source')}
        need(len(cfg)==23 and len(m)==22 and all(cfg[s]['sha256']==v['adapted_sha256'] for s,v in m.items()),'locked source roster')
        bylang={l:{s:v for s,v in cfg.items() if v['language']==l} for l in {v['language'] for v in cfg.values()}}
        allrows=C.defaultdict(dict);cnt=C.defaultdict(C.Counter);actual={}
        for i,s,l,w,lo,hi,pt,st,ev in db.execute('select lexeme_id,source_id,language,word,ipm_lower,ipm_upper,lexical_point_ipm,state,evidence from ipm_lexeme_source order by lexeme_id,source_id'):
            need(cfg[s]['language']==l and 0<=lo and (hi is None or hi>=lo) and (pt is None or pt==lo==hi),'valid frequency slot')
            allrows[i][s]=[lo,hi];cnt[s]['pairs']+=1
            cnt[s]['unknown_upper']+=hi is None;cnt[s]['finite_interval']+=hi is not None
            cnt[s]['lexical_point']+=pt is not None
            cnt[s]['zero_point']+=pt==0
            if hi is None:
                x=holds[i,s]
                need(x['word']==w and x['language']==l and x['source_sha256']==cfg[s]['sha256'],'residual exact identity')
                actual[i,s]=True
                scope=x.get('canonical_scope') or {};proper=scope.get('prior_proper_scope') or {}
                requests[s].append(dict(lexeme_id=i,language=l,recorded_word=w,registered_heads=proper.get('words',[]),registered_pos=proper.get('positions',[]),source_id=s,original_sha256=m[s]['sha256'],approved_sha256=cfg[s]['sha256'],prior_lower=lo,prior_upper=hi,prior_state=st,reason=x['reason'],recorded_scope=scope,known_native_observations=x.get('d344_native_rows',x.get('native_observation')),requested_data=REQUEST[s]['requirement']))
        need(set(actual)==set(holds),'all and only unknown slots requested')
        need(sum(v['pairs'] for v in cnt.values())==56650 and sum(v['lexical_point'] for v in cnt.values())==6673,'source pair census')
        bad=[];rank_consistency=[];exactF=0
        for i,l,w,flo,fhi in db.execute('select id,language,word,F_lower,F_upper from ipm_lexeme order by id'):
            z=allrows[i];F,cats=recalc(bylang[l],z)
            if not all(same(v,u) for v,u in zip(F,[flo,fhi])):bad.append(dict(lexeme_id=i,stored=[flo,fhi],calculated=F))
            exactF+=same(flo,fhi)
            missing=[s for s,v in z.items() if v[1] is None]
            # This is explicitly a counterfactual, NOT an IPM estimate.
            # Fix only unresolved slots at their already known lower bounds,
            # leaving all other current source intervals untouched.
            counter={s:[v[0],v[0] if v[1] is None else v[1]] for s,v in z.items()}
            Fc,_=recalc(bylang[l],counter)
            need(same(Fc[0],F[0]) and Fc[1]<=F[1]+1e-10,'counterfactual monotonicity')
            lexdata[i]=dict(language=l,word=w,F=F,counterfactual_F=Fc,missing=missing)
            if missing:
                per=[]
                for s in missing:
                    alone={k:list(v) for k,v in z.items()};alone[s][1]=alone[s][0]
                    Fs,_=recalc(bylang[l],alone)
                    per.append(dict(source=s,F_upper_reduction_if_only_this_unknown_fixed_at_lower=max(0,F[1]-Fs[1])))
                effects.append(dict(lexeme_id=i,language=l,word=w,F=F,counterfactual_F=Fc,maximum_F_upper_contribution=max(0,F[1]-Fc[1]),unresolved_sources=missing,individual_counterfactuals=per))
        need(len(lexdata)==14440,'lexeme census')
        need(not bad,'stored F must reproduce exactly under current formulas')
        scope={s:i for s,i in db.execute('select id,lexeme_id from membership')}
        for s,i in db.execute('select id,lexeme_id from ipm_scope'):
            if s in scope:need(scope[s]==i,'scope identity')
            scope[s]=i
        ranking={}
        for t in RANKS:
            counts=C.Counter()
            for model,payload in db.execute('select model,payload from '+t+' order by model'):
                r=json.loads(payload)
                q=json.loads(db.execute('select payload from stage643_current_recorded_pool where rank_table=? and model=?',(t,model)).fetchone()[0])
                pool={x['lexeme']:lexdata[x['lexeme']]['F'] for x in r['documented_candidates']}
                counter={i:lexdata[i]['counterfactual_F'] for i in pool}
                bounds,possible,winner=documented(pool)
                cb,cp,cw=documented(counter)
                if possible!=r['possible_documented_representatives'] or winner!=r['documented_representative']:rank_consistency.append([t,model])
                affected=sorted(i for i in pool if lexdata[i]['missing'])
                competitors=[]
                for kind,ref,original,cap in q['recorded_competitors']:
                    i=scope.get(ref) if kind=='internal' else None
                    if i and lexdata[i]['missing']:competitors.append(dict(lexeme_id=i,reference=ref,current_cap=cap,counterfactual_cap=lexdata[i]['counterfactual_F'][1]))
                if not affected and not competitors:counts['no_residual_candidate_or_internal_competitor']+=1;continue
                counts['with_residual_candidate_or_internal_competitor']+=1
                counts['models_with_documented_candidate_residual']+=bool(affected)
                counts['models_with_internal_competitor_residual']+=bool(competitors)
                counts['documented_winner_exists_despite_residual']+=winner is not None
                counts['possible_documented_winner_set_changed_in_counterfactual']+=set(possible)!=set(cp)
                counts['counterfactual_unique_winner_only']+=winner is None and cw is not None
                counts['strict_current_recorded_winner']+=q['strict_recorded_representative'] is not None
                rankrows.append(dict(rank_table=t,model=model,documented_candidates_with_unknown_source=affected,internal_competitors_with_unknown_source=competitors,documented_frequency_bounds=bounds,documented_possible_winners=possible,documented_winner=winner,counterfactual_bounds=cb,counterfactual_possible_winners=cp,counterfactual_winner=cw,strict_current_recorded_winner=q['strict_recorded_representative'],global_certified=False))
            ranking[t]=dict(counts)
        need(not rank_consistency,'stored documented rank recomputation')
        for s,c in sorted(cnt.items()):per_source[s]=dict(c)
    for s,rs in sorted(requests.items()):
        stem={LX:'lexique383',LK:'lexik',RNC:'rnc',RW:'ruwac'}[s]
        wjsonl(a.out/(stem+'-acquisition.jsonl'),rs)
        with (a.out/(stem+'-acquisition.tsv')).open('w',encoding='utf8',newline='') as f:
            wr=csv.writer(f,delimiter='\t',lineterminator='\n');wr.writerow(['lexeme_id','recorded_word','registered_heads','registered_pos','source_id','prior_lower','prior_upper','reason'])
            for x in rs:wr.writerow([x['lexeme_id'],x['recorded_word'],';'.join(x['registered_heads']),';'.join(x['registered_pos']),s,x['prior_lower'],'unknown',x['reason']])
    wjsonl(a.out/'lexeme-uncertainty-impact.jsonl',effects)
    wjsonl(a.out/'model-uncertainty-impact.jsonl',rankrows)
    probes=json.loads((a.inputs/'probes.json').read_text()) if (a.inputs/'probes.json').is_file() else {}
    report=dict(checkpoint='D344-final-source-lock-audit',base_sha256=BASE,source_manifest_sha256=MAN,residual_ledger_sha256=LEDGER,source_pairs=56650,lexemes=14440,source_points=6673,exact_F=exactF,finite_source_upper=55914,unknown_upper=736,
        source_census=per_source,unresolved_by_source=EXPECTED,distinct_lexemes_with_unknown_source=len(effects),
        lexemes_where_unknown_source_upper_affects_F=sum(x['maximum_F_upper_contribution']>1e-10 for x in effects),
        lexemes_where_F_ceiling_already_saturated_or_unchanged=sum(x['maximum_F_upper_contribution']<=1e-10 for x in effects),
        greatest_counterfactual_F_upper_reduction=max(x['maximum_F_upper_contribution'] for x in effects),
        rank_sensitivity=ranking,frequency_formula_reproduced_all_lexemes=True,documented_rank_reproduced=True,source_acquisition=REQUEST,
        source_access_probes=probes,lexik_special=native_special(a,rows),lexique4_diagnostic=lexique4(a,rows),
        counterfactual_is_not_imputation=True,counterfactual_definition='all unknown uppers fixed to existing lower; every other interval unchanged; sensitivity only, never persisted to index',
        source_roster_unchanged=True,methodology_unchanged=True,production_changed=False,global_certified=False,actual_lexical_IPM_recovery_complete=False,complete=False,integrity_check='ok',foreign_key_check='ok')
    wj(a.out/'receipt.json',report);print(J(report),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('base','parent','manifest','ledger','inputs','out'):p.add_argument('--'+k,type=Path,required=True)
    main(p.parse_args())
