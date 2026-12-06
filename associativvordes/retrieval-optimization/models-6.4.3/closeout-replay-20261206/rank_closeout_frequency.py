"""Read-only, deterministic finite-envelope audit of a stage 6.4.3 SQLite checkpoint.

A model's documented leader, admitted finite leader, and global completeness
are different gates. No row, binding, or decision is ever changed.
"""
import argparse, collections, gzip, hashlib, json, math, sqlite3
from pathlib import Path
from model_frequency_proof_gate import bounds, select
from automatic_frequency import p_bounds, top_five_bounds

def read(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def digest(path):
    with open(path,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def rows(path):
    with gzip.open(path,'rt',encoding='utf-8') as f: yield from map(json.loads,f)
def dump(path, values):
    data=''.join(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)+'\n' for x in values)
    path.write_bytes(gzip.compress(data.encode(),mtime=0))

def legacy_literal_upper(tag, lang, row, caps):
    """Only reuse a literal same-language bound on an unnamed legacy spelling observation."""
    hi=row.get('upper_F',100)
    if caps is None or tag not in ('newer_open','outside_open') or row.get('scope') is not None:
        return hi
    cap=caps.get((lang,row.get('word')))
    if cap is None:
        return hi
    _, safe_hi=bounds((0,cap))
    return min(hi,safe_hi)


def compute(index, queue, frequency, outside, association=None, scenario=None, protected_aliases=None, ordinary_aliases=None, model_aliases=None, documentary_outside=None, documentary_ceilings=None, extended_outside=None, extended_ceilings=None, inherited_gate=None, prior_literal_bounds=None, prior_literal_diagnostics=None, outside_grammatical_alias=None, late_outside_source_ceiling=None, additional_outside_bounds=None):
    """Compute over the supplied frozen frontier, preserving unknowns and ties."""
    db=read(index); fdb=read(frequency)
    profiles={}
    for i,lo,hi,p in db.execute('select id,F_lower,F_upper,payload from ipm_lexeme'):
        p=json.loads(p)
        profiles[i]=(bounds((lo,hi)),p.get('typed_frequency',False),bool(p.get('conflicts')))
    models={}
    pools=collections.defaultdict(dict)
    for i,f,l,p in db.execute('select id,family,language,payload from model'):
        models[i]=(f,l,json.loads(p))
    equivalent={}
    physical_model_count=len(models)
    for e in model_aliases or ():
        alias,canon=e['alias_model'],e['canonical_model']
        if alias==canon or alias in equivalent or alias not in models or canon not in models or canon in equivalent:
            raise ValueError('invalid canonical model map')
        identity=(e['family'],e['language'])
        if models[alias][:2]!=identity or models[canon][:2]!=identity or not e['preserve_original_records']:
            raise ValueError('canonical model map identity drift')
        witness=e['evidence']
        for n,m in [(1,canon),(2,alias)]:
            found=db.execute("select m.family,m.language,m.lexeme_id,b.model_id,json_extract(m.payload,'$.documented_first_component') from membership m join binding b on b.membership_id=m.id where m.id=?",(witness[f'archive_scope_{n}'],)).fetchone()
            expected=(*identity,witness[f'lexeme_{n}'],m,witness[f'first_component_{n}'])
            if found!=expected:raise ValueError('canonical model witness drift')
        a=models.pop(alias)[2]; x=models[canon][2]
        combined=collections.defaultdict(list)
        for t in (a,x):
            for k,v in (t.get('prior_frontier') or {}).items():
                if isinstance(v,list): combined[k].extend(v)
        x['prior_frontier']=dict(combined)
        equivalent[alias]=canon
    bound=set()
    documented=collections.defaultdict(dict)
    for mid,scope,le in db.execute('select b.model_id,m.id,m.lexeme_id from binding b join membership m on b.membership_id=m.id'):
        bound.add(scope)
        documented[equivalent.get(mid,mid)].setdefault(le,[]).append(scope)
    for r in rows(queue):
        scope=r['id'] if 'id' in r else r['scope']
        if scope in bound: raise ValueError('stale residual queue: '+scope)
        key=(r['family'],r['language'])
        if scope in pools[key]: raise ValueError('duplicate residual scope: '+scope)
        profile=profiles.get(r['lexeme'],((0,100),False,True))
        hi=profile[0][1]
        if not profile[2]:hi=min(hi,r.get('F_upper',100))
        model_options=r.get('alternative_models')
        model_options=None if not model_options else {equivalent.get(x['model'],x['model']) for x in model_options}
        pools[key][scope]=(r,hi,model_options)
    aliases={}
    for e in protected_aliases or ():
        arc,target=e['archive_scope'],e['canonical_binding']; mid=e['model']; key=(e['family'],e['language'])
        if arc in aliases or arc in bound or arc not in pools[key] or target!=e['canonical_owner_scope']:
            raise ValueError('invalid protected alias')
        answer=db.execute('select m.family,m.language,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=?',(target,)).fetchone()
        if answer!=(*key,e['lexeme'],e['sense'],mid):
            raise ValueError('protected alias binding identity drift')
        if not db.execute('select 1 from residual where id=? and protected=1',(arc,)).fetchone() or pools[key][arc][0]['lexeme']!=e['lexeme']:
            raise ValueError('protected alias archival identity drift')
        aliases[arc]=target
        pools[key].pop(arc)
    for e in ordinary_aliases or ():
        arc,target=e['scope'],e['canonical_membership']; key=(e['family'],e['language'])
        if arc in aliases or arc in bound or arc not in pools[key] or e['authoritative_status']!='eligible':
            raise ValueError('invalid ordinary archive alias')
        a=pools[key][arc][0]
        if a['protected'] or a['authority']!='previous_admitted_archive_scope' or (a['lexeme'],a['word'])!=(e['lexeme'],e['word']):
            raise ValueError('ordinary archive queue identity drift')
        if any(e[k] for k in ('membership_changed','protection_changed','duplicate_binding_created')) or not e['using_existing_binding']:
            raise ValueError('ordinary archive alias cannot imply a new decision')
        answer=db.execute('select m.family,m.language,m.lexeme_id,m.sense_id,b.model_id from membership m join binding b on b.membership_id=m.id where m.id=?',(target,)).fetchone()
        if answer!=(*key,e['lexeme'],e['sense'],e['documented_model']):
            raise ValueError('ordinary archive canonical identity drift')
        aliases[arc]=target
        pools[key].pop(arc)
    # A pending owner model and its exact original archival scope are two
    # records, but not independent competitors. Narrow the archive alias only
    # when the locked owner evidence identifies the exact scope and lexeme.
    if 'owner_model_resolution' in {x[0] for x in db.execute("select name from sqlite_master where type='table'")}:
        for i,pay in db.execute("select scope,payload from owner_model_resolution where status='reviewed_source_disagreement'"):
            e=json.loads(pay); f,l=e['family'],e['language']
            if i not in pools[f,l]:raise ValueError('owner conflict not in queue')
            arc=e['archive_membership_id']
            if arc in pools[f,l]:
                r,hi,_=pools[f,l][arc]
                if r['lexeme']!=e['lexeme'] or r['word']!=e['word']:raise ValueError('archive alias identity drift')
                conflict=pools[f,l][i]
                pools[f,l][i]=(conflict[0],max(conflict[1],hi),{equivalent.get(v['model'],v['model']) for v in e['alternative_models']})
                aliases[arc]=i
                pools[f,l].pop(arc)
    gated_bases=set()
    if inherited_gate:
        graw=gzip.decompress(inherited_gate.read_bytes())
        # Both published packet generations are replayable; no arbitrary role file is accepted.
        pin = hashlib.sha256(graw).hexdigest()
        locked_inventory = {
            'cd8c9ad2eed9b95ebbdf2635c564d0bee542564bc0bde9f8c6106bc46cb12f38': (2, 39),
            '9a939127d958a4c0b9ac04c3c73d37d7e4b970cd063f0e9b350fd7af9b264f54': (3, 43),
            '82c4139dbe9752867517072faa557da1191aff83aba5a275e057b61c7019974f': (4, 44),
            '8637ed10d1c0afef5756e0d5c94c626fd80cbebe178c74a7c39882cc00eac665': (5, 45),
            'fb411b16388803dd31ca1dfcb0313e7de7bda35653944e1c330bb461f877f892': (6, 46),
        }
        if pin not in locked_inventory:
            raise ValueError('inherited role review digest mismatch')
        generation, eligible = locked_inventory[pin]
        gd=json.loads(graw)
        if (gd['schema']!=f'stage643-inherited-role-methodology-review/{generation}'
            or any(gd[k] for k in ('direct_A_bypass_count','membership_changes','model_binding_changes','global_completeness_claim'))):
            raise ValueError('inherited role gate must be read-only and scope-limited')
        if len(gd['exact_scope_reviews'])!=eligible+1 or gd['rank_only_eligible']!=eligible:
            raise ValueError('inherited role review inventory mismatch')
        grammatical = {
            ('conocido','et11:family:cogn','ordinary_grammatical_participle_no_lexical_first_formative',
             'ordinary_participle','es-rene-clitic-participle-base-role.jsonl.gz'),
            ('sales','et11:family:sal','lexical_reading_on_grammatical_plural_no_lexical_first_formative',
             'same_noun_grammatical_plural','es-owner-don-and-plural-base-role.jsonl.gz'),
        }
        if generation in (5, 6):
            grammatical.add(('negarse','et11:family:neg','lexical_reading_with_grammatical_reflexive_no_lexical_first_formative',
                             'exact_historical_pronominal_alternation','es-four-final-base-role.jsonl.gz'))
        if generation==6:
            grammatical.add(('ponerla','et11:family:pon','idiomatic_enclitic_grammatical_object_no_lexical_first_formative',
                             'exact_idiomatic_preverbal_clitic_alternation','es-rene-clitic-participle-base-role.jsonl.gz'))
        diagnostic_cache = {}
        for q in gd['exact_scope_reviews']:
            scope=q['scope']; family=q['family']; lang=q['language']
            if not q['remove_derivative_competition']:
                if q['reason']!='hold_lexical_conversion_not_excluded':
                    raise ValueError('unrecognized inherited conversion hold')
                continue
            rank_role=q['pinned_role']
            if rank_role != 'inherited_base_no_lexical_first_formative':
                f=q['evidence_packet']
                if (generation not in (3,4,5,6) or lang!='es' or
                    (q['word'],family,rank_role,q['reason'],f) not in grammatical):
                    raise ValueError('unsupported grammatical ranked role '+scope)
                if db.execute('select 1 from owner_model_resolution where scope=?',(scope,)).fetchone():
                    raise ValueError('rank-only gate overlaps an owner resolution '+scope)
                packet=Path(__file__).with_name(f)
                if f not in diagnostic_cache:
                    diagnostic_cache[f]=(digest(packet),{x['scope']:x for x in rows(packet)})
                h,packet_scopes=diagnostic_cache[f]
                original=packet_scopes[scope]
                if (h!=q['evidence_packet_sha256'] or original['diagnostic_role']!=rank_role
                    or not original['preserves_membership'] or original['model_assignment'] is not None
                    or any(original[k]!=q[k] for k in ('scope','lexeme','sense','family'))
                    or original['exact_locus']!=q['source_locus']):
                    raise ValueError('grammatical documentary identity drift '+scope)
            if (not q['preserve_membership'] or q['direct_A_bypass_asserted']
                or scope in bound or scope in aliases or scope in gated_bases or scope not in pools[family,lang]):
                raise ValueError('overbroad inherited role action '+scope)
            e=pools[family,lang][scope][0]
            if q.get('authority')=='previous_admitted_archive_scope':
                if (scope,e['word'],e['lexeme'],family,lang,q['sense'],q.get('reason'))!=(
                    'et11:membership:8369','nourrir','et11:lexeme:8369','et11:family:nutr','fr','et11:sense:8369','archived_direct_phonological_inheritance'):
                    raise ValueError('unsupported archival base role')
                if (e['protected'] or e['authority']!=q['authority']
                    or db.execute('select 1 from residual where protected=1 and id=?',(scope,)).fetchone()
                    or db.execute('select 1 from owner_model_resolution where scope=?',(scope,)).fetchone()
                    or db.execute('select 1 from binding b join membership m on b.membership_id=m.id where m.lexeme_id=?',(q['lexeme'],)).fetchone()):
                    raise ValueError('archival base role is no longer an unprotected and unbound exact scope')
                gated_bases.add(scope)
                pools[family,lang].pop(scope)
                continue
            if e['protected'] or e['authority']!='fixed_642_intake' or (e['word'],e['lexeme'])!=(q['word'],q['lexeme']):
                raise ValueError('inherited role rank identity changed '+scope)
            x,=db.execute('select payload from intake_identity where id=?',(scope,)).fetchone()
            x=json.loads(x)
            if ((x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'])!=(family,lang,q['word'],q['lexeme'],q['sense'])
                or q['source_locus'] not in x['source_loci']
                or db.execute('select 1 from residual where protected=1 and id=?',(scope,)).fetchone()
                or db.execute('select 1 from membership m join binding b on m.id=b.membership_id where m.family=? and m.language=? and m.lexeme_id=?',(family,lang,q['lexeme'])).fetchone()):
                raise ValueError('inherited role intake evidence or alternative member changed '+scope)
            if q.get('reason')=='exact_historical_pronominal_alternation':
                if (q['scope']!='s642:membership:bd2a85fb8ab53f3e426e67b13e4c1b33d4da0eda1c4bbe13c119cf0b2aeafc77'
                    or hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()!=q['exact_identity_payload_sha256']
                    or not q['literature']):
                    raise ValueError('exact Spanish pronominal alternation evidence drift '+scope)
            if q.get('reason')=='exact_idiomatic_preverbal_clitic_alternation':
                disc=Path(__file__).with_name('es-ponerla-exact-clitic-role-evidence.json.gz')
                stable=hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()
                evidence=json.loads(gzip.decompress(disc.read_bytes()))['case']
                if (q['scope']!='s642:membership:81f1915935c20566412a67eae62e6451066b53dfa87d0be2ff1e0361b99fafff'
                    or digest(disc)!='a84e78b8982b7fb326ec6460a80d3f1681707fac89b8e76a2042c0cd24de35cd'
                    or stable!=q['exact_identity_payload_sha256']
                    or evidence!={k:v for k,v in q.items() if k!='authority'}):
                    raise ValueError('exact Spanish idiomatic clitic evidence drift '+scope)
            if q.get('proof_packet'):
                proof_path=Path(__file__).with_name(q['proof_packet'])
                if (q['scope']!='s642:membership:d7accf21b1ace684b995eaa90f6cddb21c0247241c5877cc2f36ee3abf951203'
                    or digest(proof_path)!=q['proof_packet_sha256']
                    or hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode()).hexdigest()!=q['exact_identity_payload_sha256']
                    or db.execute('select 1 from owner_model_resolution where scope=?',(scope,)).fetchone()):
                    raise ValueError('exact Italian DON role evidence drift '+scope)
            gated_bases.add(scope)
            pools[family,lang].pop(scope)
        if len(gated_bases)!=eligible:
            raise ValueError('unexpected inherited role gate size')
    scenario_cases = scenario if isinstance(scenario, (tuple,list)) else ([scenario] if scenario else [])
    treated_scope_ids = []
    for case in scenario_cases:
        scope,mid=case['scope'],case['documented_model']; f,l=case['family'],case['language']
        saved=pools[f,l].pop(scope)
        if saved[0]['lexeme']!=case['lexeme'] or not saved[2] or mid not in saved[2]:
            raise ValueError('scenario scope or model identity drift')
        archive=case['archive_membership_id']
        treated_scope_ids.extend((scope,archive))
        if archive in pools[f,l]:
            original=pools[f,l].pop(archive)
            if original[0]['lexeme']!=case['lexeme'] or original[0]['word']!=case['word']:
                raise ValueError('scenario archive identity drift')
        if mid in models and models[mid][:2]!=(f,l):raise ValueError('scenario dimensions')
        models.setdefault(mid,(f,l,{}))
        documented[mid].setdefault(case['lexeme'],[]).append(scope)
    outside={r['model']:r for r in rows(outside)}
    outside_fully_captured={m for m,x in outside.items() if not x.get('finite_documentary_only')}
    documentary_models=set()
    if documentary_outside:
        if digest(documentary_outside)!='48bd6bc8483c2a1fa02e82d57bce607f613579fe7762f23ed7f78d675ff215bd':
            raise ValueError('new documentary frontier digest mismatch')
        for r in rows(documentary_outside):
            m=r['model']
            if m in outside or m not in models or not r.get('finite_documentary_only') or r.get('global_candidate_inventory_closed') is not False:
                raise ValueError('invalid partial documentary candidate model '+m)
            outside[m]=r
            documentary_models.add(m)
    ceilings={}
    if documentary_ceilings:
        if digest(documentary_ceilings)!='e511b6af3d22e57a0450be3870b5046c6a8ef1cf9e56210f2da38843b464215b':
            raise ValueError('documentary spelling ceiling digest mismatch')
        from read_conditional_documentary_ceilings import verify_documentary_ceilings
        ceilings=verify_documentary_ceilings(db,outside,documentary_models,list(rows(documentary_ceilings)))
    ext_seen=set()
    ext_models=set()
    invalidated=set()
    if extended_outside:
        if digest(extended_outside)!='8a522fae47e9648bf26b7b042b5ada6d8e83cc0bac217793f563cf62d247c1ca':
            raise ValueError('extended documentary frontier digest mismatch')
        for q in rows(extended_outside):
            mid=q['model']
            if (mid not in models or mid in ext_models or q['finite_documentary_only'] is not True
            or q['global_candidate_inventory_closed'] is not False):
                raise ValueError('invalid four-lane partial model')
            ext_models.add(mid)
            was_legacy=mid in outside_fully_captured
            if type(q['invalidate_legacy_captured_finite_claim']) is not bool:
                raise ValueError('invalid legacy capture flag')
            # The prior source inventory never covers a newly added independent lane.
            if was_legacy:
                invalidated.add(mid)
                outside_fully_captured.discard(mid)
            aggregate=outside.setdefault(mid,{'observed_outside_candidates':[]})
            current=aggregate['observed_outside_candidates']
            keys={x['key'] for x in current}
            for c in q['observed_outside_candidates']:
                k=c['key']
                if k in keys or not c['observations'] or any(k!=e['word']+'\t'+e['pos'] for e in c['observations']):
                    raise ValueError('duplicated or mis-keyed four-lane candidate')
                if c['every_observed_reading_is_excluded_from_this_model_only'] or c['every_observed_reading_is_grammatical_or_owner_excluded']:
                    raise ValueError('excluded four-lane candidate')
                keys.add(k)
                ext_seen.add((mid,k))
                current.append(c)
    ext_ceiling_values={}
    if extended_ceilings:
        if digest(extended_ceilings)!='11c64eb56d44ba238729d54afd960704805e2f20504e7e130fcefb536ca0885d':
            raise ValueError('extended corpus ceilings digest mismatch')
        from read_conditional_documentary_ceilings import verify_extended_documentary_ceilings
        ext_ceiling_values=verify_extended_documentary_ceilings(db,outside,ext_seen,list(rows(extended_ceilings)))
    if late_outside_source_ceiling:
        from verify_fr_puritaine_lexique_upper import packet_row
        supplemental=packet_row(late_outside_source_ceiling)
        k=(supplemental['model'],supplemental['key'])
        validated=verify_extended_documentary_ceilings(db,outside,ext_seen,[supplemental])
        if k not in ext_ceiling_values or validated[k]>=ext_ceiling_values[k]:
            raise ValueError('supplement does not strictly narrow the existing origin-locked ceiling')
        ext_ceiling_values.update(validated)
    for alias,canon in equivalent.items():
        if alias not in outside or canon not in outside:
            outside_fully_captured.discard(canon)
        seen={x['key']:x for x in outside.get(canon,{}).get('observed_outside_candidates',[])}
        for e in outside.get(alias,{}).get('observed_outside_candidates',[]):
            if e['key'] not in seen:
                seen[e['key']]=e
                continue
            x=seen[e['key']]
            x['observations']+=e['observations']
            x['highest_observed_ceiling']=max(x['highest_observed_ceiling'],e['highest_observed_ceiling'])
            for k in ('every_observed_reading_is_excluded_from_this_model_only','every_observed_reading_is_grammatical_or_owner_excluded'):
                x[k]=x[k] and e[k]
        outside[canon]={'observed_outside_candidates':[seen[k] for k in sorted(seen)]}
    exact_outside_aliases=set()
    if outside_grammatical_alias:
        from stage643_exact_outside_grammatical_alias import remove_rank_edges
        exact_outside_aliases.update(remove_rank_edges(db,outside,extended_outside,ext_seen,outside_grammatical_alias))
    spelling={(l,w):json.loads(p)['F_spelling_bound'][1] for l,w,p in fdb.execute('select language,word,payload from spelling')}
    scores=collections.defaultdict(dict)
    out=[]; impacts=collections.defaultdict(lambda:[0,0,0]); counts=collections.Counter()
    associations={} if association is None else association
    for mid,(f,l,p) in sorted(models.items()):
        members=documented[mid]; evidence=[]; residual=[]; outside_open=[]; outside_bounded=[]
        for le,scopes in sorted(members.items()):
            iv,t,_=profiles.get(le,((0,100),False,True))
            evidence.append(dict(scope=le,lexeme=le,model=mid,F=list(iv),confirmed_membership=True,
                                 first_component_proven=True,exact_lexeme_frequency=t,excluded=False))
        proof=select(mid,evidence,True)
        floor=max((x['F'][0] for x in evidence if x['exact_lexeme_frequency']),default=0)
        for scope,(r,hi,options) in sorted(pools[f,l].items()):
            if (options and mid not in options) or (r['lexeme'] in members):continue
            bounded=hi<floor
            impacts[scope][0 if bounded else 1]+=1
            residual.append([scope,hi,bounded])
        for r in outside.get(mid,{}).get('observed_outside_candidates',[]):
            if r['every_observed_reading_is_excluded_from_this_model_only'] or r['every_observed_reading_is_grammatical_or_owner_excluded']:continue
            hi=min(r['highest_observed_ceiling'],
                   max((spelling.get((l,x['word']),100) for x in r['observations']),default=100))
            previous_hi=hi
            if (mid,r['key']) in ceilings:
                hi=min(hi,ceilings[mid,r['key']])
                counts['partial_documentary_recomputed_ceilings']+=1
                counts['partial_documentary_narrowed_ceilings']+=hi<previous_hi
                counts['partial_documentary_new_strict_bounds']+=hi<floor<=previous_hi
            if (mid,r['key']) in ext_ceiling_values:
                hi=min(hi,ext_ceiling_values[mid,r['key']])
                counts['extended_corpus_recomputed_ceilings']+=1
                counts['extended_corpus_narrowed_ceilings']+=hi<previous_hi
                counts['extended_corpus_new_strict_bounds']+=hi<floor<=previous_hi
            if additional_outside_bounds and (mid,r['key']) in additional_outside_bounds:
                old_hi=hi
                cap=additional_outside_bounds[mid,r['key']]
                if not 0<=cap<=100:raise ValueError('invalid outside upper bound')
                hi=min(hi,cap)
                counts['additional_outside_narrowed']+=hi<old_hi
                counts['additional_outside_strict']+=hi<floor<=old_hi
            (outside_bounded if hi<floor else outside_open).append([r['key'],hi])
        prior_open=[]
        for tag in ('archive_open','newer_open','outside_open'):
            for r in (p.get('prior_frontier') or {}).get(tag,[]):
                if r.get('scope') not in bound and r.get('scope') not in aliases and r.get('scope') not in pools[f,l] and r.get('scope') not in treated_scope_ids and r.get('scope') not in gated_bases and r.get('upper_F',100)>=floor:
                    old_hi=r.get('upper_F',100)
                    hi=legacy_literal_upper(tag,l,r,prior_literal_bounds)
                    if hi<old_hi and prior_literal_diagnostics is not None:
                        prior_literal_diagnostics.append({'model':mid,'family':f,'language':l,'legacy_tag':tag,
                            'word':r['word'],'before_upper_F':old_hi,'after_upper_F':hi,'incumbent_lower_F':floor,
                            'strictly_dominated':hi<floor})
                    if hi>=floor:
                        prior_open.append([tag,r.get('scope'),hi])
        winner=proof['representative_lexeme'];admitted=winner if not any(not x[2] for x in residual) else None
        captured=admitted if mid in outside_fully_captured and not outside_open and not prior_open else None
        # A model's maximum F in the captured pool: lower is supported by a known
        # positive typed lexeme; unknown competitors can only widen the upper.
        high=max([floor]+[x['F'][1] for x in evidence]+[x[1] for x in residual]+[x[1] for x in outside_open+outside_bounded]+[x[2] for x in prior_open])
        a=bounds(associations.get(mid,(0,100))); score=p_bounds([floor,high],a)
        if members or residual or outside_open or outside_bounded or prior_open:scores[f,l][mid]=score
        out.append(dict(model=mid,family=f,language=l,documented_lexemes=sorted(members),
                        possible_documented_representatives=sorted(x['lexeme'] for x in evidence if x['F'][1]>=floor),
                        representative_open_scopes=proof['open_competitors'],
                        documented_winner=winner,admitted_finite_winner=admitted,
                        captured_finite_winner=captured,finite_F=[floor,high],A=list(a),finite_P=score,
                        residual=residual,outside_open=outside_open,outside_bounded=outside_bounded,
                        prior_open=prior_open,global_certified=False))
        counts.update({'models':1,'active_models':bool(members),'documented_winners':bool(winner),
                       'admitted_finite_winners':bool(admitted),'captured_finite_winners':bool(captured),
                       'bound_comparisons':sum(x[2] for x in residual),'open_comparisons':sum(not x[2] for x in residual)})
    finite={mid:z for _,pool in scores.items() for mid,z in top_five_bounds(pool).items()}
    for r in out:r['finite_top_five']=finite.get(r['model'])
    for k,p in pools.items():
        for scope in p:
            if not any(impacts[scope]): impacts[scope][2]=1
    counts['exact_alias_scopes_ignored_in_competition']=len(aliases)
    counts['globally_certified']=0
    if inherited_gate:
        counts['reviewed_inherited_base_scopes_held_out_of_derivative_competition']=len(gated_bases)
        counts['reviewed_base_membership_mutations']=0
    counts['physical_model_ids']=physical_model_count
    counts['exact_model_aliases']=len(equivalent)
    counts['scopes_bounded_in_all_existing_comparisons']=sum(k>0 and n==0 for k,n,_ in impacts.values())
    counts['scopes_with_open_comparisons']=sum(n>0 for _,n,_ in impacts.values())
    counts['scopes_without_distinct_existing_comparisons']=sum(x for _,_,x in impacts.values())
    counts['finite_models_excluded_from_top5']=sum(not z['possible_top5'] for z in finite.values())
    counts['scopes']=sum(map(len,pools.values()));counts['models_with_A_evidence']=len(set(associations)&set(models))
    if documentary_outside:
        only=[x for x in out if x['model'] in documentary_models]
        assert not any(x['captured_finite_winner'] for x in only)
        counts.update(partial_documentary_models=len(only),
                      partial_documentary_headwords=sum((x['model'],k) not in ext_seen for x in only for k,_ in x['outside_open']+x['outside_bounded']),
                      partial_documentary_open=sum((x['model'],k) not in ext_seen for x in only for k,_ in x['outside_open']),
                      partial_documentary_bounded=sum((x['model'],k) not in ext_seen for x in only for k,_ in x['outside_bounded']),
                      partial_documentary_certified=0)
    if extended_outside:
        assert not any(x['captured_finite_winner'] for x in out if x['model'] in ext_models)
        ext_bounded=sum((x['model'],k) in ext_seen for x in out for k,_ in x['outside_bounded'])
        ext_open=sum((x['model'],k) in ext_seen for x in out for k,_ in x['outside_open'])
        assert ext_bounded+ext_open+len(exact_outside_aliases)==len(ext_seen)
        counts.update(extended_documentary_models=len(ext_models),extended_documentary_routes=len(ext_seen),
                      extended_documentary_open=ext_open,extended_documentary_bounded=ext_bounded,
                      extended_legacy_capture_inventories_invalidated=len(invalidated))
    if exact_outside_aliases:
        counts['exact_outside_grammatical_aliases_not_competing']=len(exact_outside_aliases)
    db.close();fdb.close()
    return dict(counts),out,[dict(scope=i,bounded=k,open=n,no_comparison=bool(z)) for i,(k,n,z) in sorted(impacts.items())]

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for x in ('index','queue','frequency','outside','out'):p.add_argument('--'+x,type=Path,required=True)
    p.add_argument('--heritage-delta',type=Path)
    p.add_argument('--documentary-outside',type=Path)
    p.add_argument('--documentary-ceilings',type=Path)
    p.add_argument('--extended-outside',type=Path)
    p.add_argument('--extended-ceilings',type=Path)
    p.add_argument('--inherited-role-gate',type=Path)
    p.add_argument('--protected-aliases',type=Path)
    p.add_argument('--outside-grammatical-alias',type=Path)
    p.add_argument('--late-outside-source-ceiling',type=Path)
    p.add_argument('--ordinary-aliases',type=Path)
    p.add_argument('--model-aliases',type=Path)
    a=p.parse_args()
    args=(a.index,a.queue,a.frequency,a.outside)
    alias_docs=json.loads(a.protected_aliases.read_text())['matched_protected_aliases'] if a.protected_aliases else None
    ordinary_docs=None
    if a.ordinary_aliases:
        if digest(a.ordinary_aliases)!='01dd7e2b3acd345259145001c7c71d2fc7ab0dfd766b7502a1b45451125d9cc1':
            raise ValueError('unreviewed ordinary alias input')
        ordinary_docs=list(rows(a.ordinary_aliases))
    model_docs=None
    if a.model_aliases:
        if digest(a.model_aliases)!='b31d2ceb2dba9b3a51dac42bd9e342f53385911cf19d9d18ae5e74b414d74ae6':
            raise ValueError('unreviewed model alias input')
        model_docs=json.loads(a.model_aliases.read_text())['canonical_model_aliases']
    baseline, rr, pending=compute(*args,protected_aliases=alias_docs,ordinary_aliases=ordinary_docs,model_aliases=model_docs,documentary_outside=a.documentary_outside,documentary_ceilings=a.documentary_ceilings,extended_outside=a.extended_outside,extended_ceilings=a.extended_ceilings,inherited_gate=a.inherited_role_gate,outside_grammatical_alias=a.outside_grammatical_alias,late_outside_source_ceiling=a.late_outside_source_ceiling)
    a.out.mkdir(parents=True,exist_ok=False)
    dump(a.out/'model-audit.jsonl.gz',rr);dump(a.out/'pending-ranking-impact.jsonl.gz',pending)
    receipt={'counts':baseline,'inputs':{k:digest(getattr(a,k)) for k in ('index','queue','frequency','outside')},
             'claim':'finite observed and admitted pools only, not complete model or affiliation horizon'}
    if a.documentary_outside:receipt['inputs']['documentary_outside']=digest(a.documentary_outside)
    if a.documentary_ceilings:receipt['inputs']['documentary_ceilings']=digest(a.documentary_ceilings)
    if a.extended_outside:receipt['inputs']['extended_outside']=digest(a.extended_outside)
    if a.extended_ceilings:receipt['inputs']['extended_ceilings']=digest(a.extended_ceilings)
    if a.inherited_role_gate:
        receipt['inputs']['inherited_role_gate']=digest(a.inherited_role_gate)
        receipt['reviewed_inherited_base_non_derivative_scopes']=sorted(
            x['scope'] for x in json.loads(gzip.decompress(a.inherited_role_gate.read_bytes()))['exact_scope_reviews']
            if x['remove_derivative_competition'])
    if a.outside_grammatical_alias:receipt['inputs']['outside_grammatical_alias']=digest(a.outside_grammatical_alias)
    if a.late_outside_source_ceiling:receipt['inputs']['late_outside_source_ceiling']=digest(a.late_outside_source_ceiling)
    if a.protected_aliases:receipt['inputs']['protected_aliases']=digest(a.protected_aliases)
    if a.ordinary_aliases:receipt['inputs']['ordinary_aliases']=digest(a.ordinary_aliases)
    if a.model_aliases:receipt['inputs']['model_aliases']=digest(a.model_aliases)
    if a.heritage_delta:
        receipt['inputs']['heritage_delta']=digest(a.heritage_delta)
        from heritage_adjudication import load,adjudicate,MODELS,SCOPE
        src=load(a.heritage_delta)
        compare={}
        for name in (*MODELS, 'thll_verbal_route'):
            normalized = 'alternative' if name == 'thll_verbal_route' else name
            scenario=next(x for x in adjudicate(src,normalized) if x['scope']==SCOPE)
            if name == 'thll_verbal_route':
                scenario.update(heritage_scenario=name,
                    chain='heres/heredis → hereditas → hereditare → hériter → héritage')
            _,sc,_=compute(*args,scenario=scenario,protected_aliases=alias_docs,ordinary_aliases=ordinary_docs,model_aliases=model_docs,documentary_outside=a.documentary_outside,documentary_ceilings=a.documentary_ceilings,extended_outside=a.extended_outside,extended_ceilings=a.extended_ceilings,inherited_gate=a.inherited_role_gate,outside_grammatical_alias=a.outside_grammatical_alias,late_outside_source_ceiling=a.late_outside_source_ceiling)
            wanted=[x for x in sc if (x['family'],x['language'])==(scenario['family'],scenario['language'])]
            compare[name]=[{k:v for k,v in x.items() if k not in ('residual','outside_open','outside_bounded','prior_open')} for x in wanted]
        (a.out/'heritage-rank-scenarios.json').write_text(json.dumps(compare,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
        receipt['heritage_scenarios']='two requested historical routes plus ThLL verbal route; unresolved A/P and global ranking remain uncertified'
    receipt['output_sha256']={x.name:digest(x) for x in sorted(a.out.iterdir())}
    (a.out/'receipt.json').write_text(json.dumps(receipt,sort_keys=True,indent=2)+'\n')
    print(json.dumps(receipt,sort_keys=True,indent=2))
if __name__=='__main__':main()
