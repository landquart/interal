"""Replays 2 exact DE recorded-pool owner and comparator partitions; no database writes."""
import hashlib,json,math,sqlite3,sys,unicodedata
from pathlib import Path
H=Path(__file__).parent
def h(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def ck(v,s):
    if not v:raise ValueError(s)
BASE='stage643_owner_postroot_batch_model_split'
EDGE='stage643_owner_postroot_batch_scope_route'
POOL='stage643_current_recorded_pool'
T=('stage643_model_rank','stage643_working_rank')
A=('stage643_original_cap_model_disposition','stage643_archive_head_disposition','stage643_archive_POS_disposition')
HOLD=('residual','direct_model_review','direct_preferred_model','stage643_v181_reconciled_census','stage643_v181_exact_donor_and_scope_proofs','stage643_v181_comparison_routes')
def norm(w):return unicodedata.normalize('NFC',w).casefold()
def ro(p):return sqlite3.connect(Path(p).resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def exact(c,t,where,args):
    v=c.execute(f'SELECT payload FROM {t} WHERE {where}',args).fetchall();ck(len(v)==1,t)
    return v[0][0]
def verify(c, cfg, sources):
    got=[]
    source_index={(z['sha256'],j['line'],j['sha256']):j for z in sources for j in z['heads']}
    ck(len(source_index)==sum(len(z['heads']) for z in sources),'duplicate frozen source row')
    for m, p in cfg.items():
        old=p['predecessor'];cohort={};pins=[];last=None
        events=[(None,r) for r, in c.execute(f'SELECT payload FROM {BASE} WHERE legacy_model=?',(old,))]
        events+=c.execute(f'SELECT revision,payload FROM {BASE}_history WHERE legacy_model=? ORDER BY revision',(old,)).fetchall()
        ck([[rev,h(s)] for rev,s in events]==p['events'],'owner event drift:'+m)
        for rev,s in events:
            j=json.loads(s);last=j; ident=j['original_admitted_binding_locks']; routes=j['exact_scope_routing']; moves=j['exact_owner_rows']
            ck(j['authority']=='user_direct_correction' and j['legacy_model_survives'] and j['no_historical_membership_or_frequency_mutation'] and not j['comparator_arrays_copied_to_children'] and not j['suspended_scope_locks_kept_on_legacy'] and not j['strict_or_global_certification_preserved'], 'owner authority semantics')
            ck(ident.keys()==routes.keys()==j['original_membership_payloads'].keys() and set(moves)=={s for s,x in routes.items() if x!=old},'partition')
            if cohort:ck({k for k,(v,x) in cohort.items() if v==old}==set(ident),'unaccounted second partition')
            for k,x in ident.items():
                src=json.loads(j['original_membership_payloads'][k]); z=(x['lexeme'],x['sense'],x['word'])
                ck((src['lexeme'],src['sense'],src['word'])==z and (k not in cohort or cohort[k]==(old,z)), 'owner scope identity')
                dst=routes[k];cohort[k]=(dst,z)
                if dst!=old:
                    where='scope=? AND legacy_model=? AND child_model=?'
                    raw=exact(c,EDGE,where,(k,old,dst)) if rev is None else exact(c,EDGE+'_history','revision=? AND '+where,(rev,k,old,dst))
                    edge=json.loads(raw);ck(edge['exact_owner_row']==moves[k] and edge['packet_sha256']==j['packet_sha256'] and edge.get('revision')==rev,'owner scope edge');pins.append(h(raw))
            for rt in T:
                rr,pr=map(json.loads,j['original_rank'][rt]);ck(rr['model']==pr['model']==old and {x['lexeme'] for x in rr['documented_candidates']}=={x['lexeme'] for x in ident.values()}, 'original cohort rank')
                ck(all(e[0]=='external' and norm(e[1]) in p['routes'] for e in pr['recorded_competitors']),'unmapped historical event edge')
        ck(last is not None,'owner route absent')
        for k,(v,z) in cohort.items():
            r=c.execute('SELECT b.model_id,m.lexeme_id,m.sense_id,i.word FROM binding b JOIN membership m ON m.id=b.membership_id JOIN lexical_identity i ON i.id=m.lexeme_id WHERE m.id=?',(k,)).fetchall()
            ck(r==[(v,*z)],'current owner route drift')
        for t in HOLD:
            ck(not c.execute(f'SELECT 1 FROM {t} WHERE instr(payload,?)>0 LIMIT 1',('"'+m+'"',)).fetchone(),'held exact scope '+t)
        ck(not c.execute('SELECT 1 FROM suspended_experimental_binding WHERE model_id=?',(m,)).fetchone(),'suspended scope')
        for dst in {v for v,_ in cohort.values()}:
            ck({k for k, in c.execute('SELECT membership_id FROM binding WHERE model_id=?',(dst,))}=={k for k,(v,_) in cohort.items() if v==dst},'unmapped binding in routed model '+dst)
        md=exact(c,'model','id=?',(m,));d=json.loads(md)
        ck(d['historical_superseded_model']==old and not d['unassigned_intake_competitors'] and d['proof']['open_competitors']==[] and d['conditional_representative'] is None,'unresolved child model')
        for rt in T:
            rr=exact(c,rt,'model=?',(m,));pp=exact(c,POOL,'rank_table=? AND model=?',(rt,m));r,z=map(json.loads,(rr,pp))
            ck(not any(r[k] for k in ('open_internal_competitors','open_external_competitors','open_prior_competitors')) and not z['recorded_competitors'] and z['status']=='coverage_recheck_required' and z['strict_recorded_representative'] is None and r['strict_representative_within_documented_and_recorded_residual_pool'] is None and r['new_or_changed_model_competitor_coverage_requires_recheck'] and not any(x['global_certified'] or x['coverage_complete'] for x in (r,z)),'child rank scope')
            cand={a['lexeme']:a['F'] for a in r['documented_candidates']};w=r['documented_representative'];lo,hi=cand[w]
            own={k:x for k,(v,x) in cohort.items() if v==m};ck(set(cand)=={x[0] for x in own.values()},'current documented roster');
            typed={a['lexeme']:a['typed_frequency'] for a in r['documented_candidates']}
            ck(typed[w] and all(math.isfinite(a) and math.isfinite(b) and 0<=a<=b<=100 for a,b in cand.values()),'improper champion or bound')
            for k,(lex,_,_) in own.items():
                ck(c.execute('SELECT F_lower,F_upper,typed_frequency FROM binding WHERE membership_id=?',(k,)).fetchall()==[(*cand[lex],int(typed[lex]))],'binding evidence differs from rank')
            upper=max((v[1] for l,v in cand.items() if l!=w),default=0.0)
            ck(upper<lo and r['frequency_bounds']==[lo,hi] and z['representative_F_lower']==lo and z['possible_documented_representatives']==r['possible_documented_representatives']==[w],'strict winner does not follow')
            evidence={}
            for t in A:
                raw=exact(c,t,'rank_table=? AND model=?',(rt,old));j=json.loads(raw)
                ck(h(raw)==p['archive'][rt][t] and j['model']==old and j['rank_table']==rt and not j['global_certified'],'archive identity')
                for e in j['recorded_competitors']:
                    k=norm(e[1]);ck(e[0]=='external' and k in p['routes'],'unmapped archived edge')
                    route=p['routes'][k]
                    if route['route']=='unchanged_strict_typed_archive_cap':
                        ck(e[2]==e[3]==route['upper']<lo,'archived unchanged cap not strict');upper=max(upper,e[2])
                    else:
                        ck(route['separate_destination']!=m and c.execute('SELECT 1 FROM model WHERE id=?',(route['separate_destination'],)).fetchone(),'outside comparator destination not live')
                        word=k.split('\t',1)[0]; ws=route['source_lexical_rows']
                        ck(ws or route['independent_witness'],'no retained source witness')
                        for y in ws:
                            a=source_index[y['source_sha256'],y['line'],y['row_sha256']]
                            ck(norm(a['word'])==word and ('\t' not in k or a['pos']==k.split('\t')[1]),'raw lexical witness identity')
                        sources_for_edge=[source_index[y['source_sha256'],y['line'],y['row_sha256']] for y in ws]
                        literal=lambda a:' '.join([a.get('etymology_text') or '',*(a.get('etymology_texts') or [])])
                        need_parts={
                           'reflexionsgrad':('Reflexion','Grad'),'reflexionsvermögen':('Reflexion','Vermögen'),
                           'korrekturfahne':('Korrektur','Fahne'),'korrekturleser':('Korrektur','Leser'),
                           'marktkorrektur':('Markt','Korrektur'),'korrektheit':('korrekt','-heit'),
                        }
                        if word in need_parts:
                            ck(any(all(z in literal(j) for z in need_parts[word]) for j in sources_for_edge),
                               'original morphology did not replay')
                        if word in ('reflexionsgrad','reflexionsvermögen'):
                            prior=[json.loads(r) for r, in c.execute('SELECT payload FROM stage643_v161_comparison_routes WHERE instr(payload,?)>0',(e[1].split('\t')[0],))]
                            ck(sum(x.get('record')==e and x.get('model')==old and x.get('destination')==route['separate_destination']
                                   and x.get('status')=='live_rerouted' for x in prior)==1,
                               'prior exact reflexio route not replayable')
                        if word=='beissreflex':
                            primary=[j for j in sources_for_edge if j['word']=='Beißreflex' and 'beißen + Reflex' in literal(j)]
                            ck(len(primary)==1 and len(primary[0]['senses'])==3,'exact shared formation of all three senses missing')
                            ck(any(j['word']=='Beissreflex' and any(x.get('alt_of')==[{'word':'Beißreflex'}] for x in j['senses'])
                                   for j in sources_for_edge),'Swiss alias not explicit')
                            census=[json.loads(z) for z, in c.execute("SELECT payload FROM stage643_v181_reconciled_census WHERE json_extract(payload,'$.reference')=?",('Beißreflex\tnoun',))]
                            ck(len(census)==1 and len(census[0]['slots'])==3 and all(j['status']=='undecided' for j in census[0]['slots']),
                               'old three admission holds must be preserved')
                        if word=='korrigieren':
                            ck(sum(j['pos']=='verb' and 'corrigere' in literal(j) for j in sources_for_edge)==2,
                               'bare verb distinct route lacks both editions')
                            ck(any(j['word']=='Korrigieren' and any(x.get('form_of')==[{'word':'korrigieren'}] for x in j['senses'])
                                   for j in sources_for_edge),'nominalized alias not explicit')
                    evidence[e[1]]={'original':e,'route':route}
            ck(set(map(norm,evidence))==set(p['routes']),'archived roster not jointly exhaustive')
            live_parent=json.loads(exact(c,POOL,'rank_table=? AND model=?',(rt,old)))
            ck({norm(e[1]) for e in live_parent['recorded_competitors']}<=set(p['routes']),'unexpected present predecessor edge')
            got.append(dict(rank_table=rt,model=m,winner=w,F=[lo,hi],maximum_possible_F=upper,exact_scopes=own,
              routed_out_scopes={k:[v,x] for k,(v,x) in cohort.items() if v!=m},model_payload_sha256=h(md),rank_payload_sha256=h(rr),current_recorded_pool_sha256=h(pp),
              archive_routing=evidence,owner_event_locks=p['events'],owner_move_hashes=pins,archive_pins=p['archive'][rt],predecessor=old))
    return dict(models=got,frozen_source_heads=sources,global_certified=False,scope='recorded and documented competition only; old caps retained, no membership admission')
if __name__=='__main__':
    pins=json.loads((H/'locks.json').read_text())
    with ro(sys.argv[1]) as c:
        c.execute('pragma query_only=ON')
        j=verify(c,pins['models'],pins['source_witnesses'])
    print(json.dumps(j,ensure_ascii=False,sort_keys=True,indent=2))
