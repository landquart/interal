"""Plan the next proof campaigns using a locked checkpoint without modifying it."""
import argparse, collections, gzip, hashlib, json, sqlite3
from pathlib import Path

def read(path):
    return sqlite3.connect(path.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def digest(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def jsonrows(p):
    with gzip.open(p,'rt') as f:
        yield from map(json.loads,f)
def canon(r):
    return json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)
def loci(x):
    for z in (x or {}).get('source_loci',[]):
        if isinstance(z,list) and len(z)>=5:
            yield z[:5]
        elif isinstance(z,dict) and z.get('raw_sha256') and z.get('url') and 'slot' in z:
            yield [z.get('kind','article'),z['url'],z.get('line',0),z['raw_sha256'],z['slot']]
def main(a):
    receipt=json.loads((a.rank/'receipt.json').read_text())
    for k,p in [('index',a.index),('queue',a.queue)]:
        if digest(p)!=receipt['inputs'][k]:raise ValueError('input lock mismatch: '+k)
    for k in ('model-audit.jsonl.gz','pending-ranking-impact.jsonl.gz'):
        if digest(a.rank/k)!=receipt['output_sha256'][k]:raise ValueError('ranking payload lock mismatch: '+k)
    impact={r['scope']:r for r in jsonrows(a.rank/'pending-ranking-impact.jsonl.gz')}
    by_model={r['model']:r for r in jsonrows(a.rank/'model-audit.jsonl.gz')}
    with read(a.index) as db,read(a.owner) as owner:
        prior={i:json.loads(p) for i,p in owner.execute('select id,payload from archival_diagnostic')}
        intake={i:json.loads(p) for i,p in db.execute('select id,payload from intake_identity')}
        special={i:(s,json.loads(p)) for i,s,p in db.execute('select scope,status,payload from owner_model_resolution')}
        bound={i:m for i,m in db.execute('select membership_id,model_id from binding')}
        provenance=dict(db.execute('select scope,packet_sha256 from restored_binding_provenance'))
        lexical={i:(lo,hi,json.loads(p)) for i,lo,hi,p in db.execute('select id,F_lower,F_upper,payload from ipm_lexeme')}
    base_role={}
    role_pins={
        'es-criar-base-role.jsonl.gz':'05017a84563633c9fdacb1f3ad9ab59e3e02c5a5b046a7287424652f823c65ac',
        'es-anima-base-role.jsonl.gz':'4c79a3d48bd6c0cd0022448bada199275d542da890c173dd702cbb6bf96ca162',
        'es-fierro-base-role.jsonl.gz':'d0886a7b8d168a3dbe6cf25769ff9d47671b9c1d38db19b26f73d8b3814cb914',
        'es-fundo-base-role.jsonl.gz':'344a87a1bdd1eb5b6827f6e4266674f8c66912233ae0367c8243dd01ff9f1502',
        'es-critical-base-role.jsonl.gz':'7e7f7b0e4a821982f37f86ca2b3eb98f02f138569e4c88203ab8bec3fae92fce',
        'fr-tisser-base-role.jsonl.gz':'faba535f238708a1a0ebd1901f958e3c7b7fbab11412b1c8078c42bc40195de1',
        'es-owner-don-and-plural-base-role.jsonl.gz':'9528673a52b8dbd7bedf2516dffc3291be9642b086186ae466a6cab3355cba39',
        'es-rene-clitic-participle-base-role.jsonl.gz':'0f9854bf558770ee5dc2211d30d66e0d94adc191f1b65dc499f96f057b64b15e',
        'es-simil-unmarked-base-role.jsonl.gz':'8a00ccdafe8a3be1c471b389d4b7b0b4b9094c5f0411a3cbb0207060b80bd17b',
        'es-four-final-base-role.jsonl.gz':'7cab982819ab67ca84f0cf28fc59175019ae4e81f86501a6e4ad2dd7cb808499',
        'es-diciente-base-role.jsonl.gz':'87bdcb1da439e607dde96b6717be8ad35a32b9d8a98a8b137b6d3dfdf7541fcf',
        'it-donare-exact-base-role.jsonl.gz':'42a9d0c84e6635439cb6491acb3fee78a4d42b29592583acac385143b4d77993',
    }
    for role_packet in a.base_role or ():
        if digest(role_packet)!=role_pins.get(role_packet.name):
            raise ValueError('base role packet lock mismatch')
        for d in jsonrows(role_packet):
            i=d['scope']; x=intake[i]
            if i in base_role or x['family']!=d['family'] or x['lexeme_id']!=d['lexeme'] or x['sense_id']!=d['sense']:
                raise ValueError('base role scope changed '+i)
            locus=d.get('exact_authorized_scope_locus',d.get('exact_locus'))
            if locus not in x['source_loci']:
                raise ValueError('base role source changed '+i)
            if 'exact_identity_payload_sha256' in d and hashlib.sha256(canon(x).encode()).hexdigest()!=d['exact_identity_payload_sha256']:
                raise ValueError('base role lexical lock changed '+i)
            if not d['preserves_membership'] or d['model_assignment'] is not None or d.get('documentary_role',d.get('diagnostic_role'))not in ('inherited_base_no_lexical_first_formative','lexical_reading_on_grammatical_plural_no_lexical_first_formative','ordinary_grammatical_participle_no_lexical_first_formative','idiomatic_enclitic_grammatical_object_no_lexical_first_formative','lexical_reading_on_substantivized_base_no_marked_formative','lexical_reading_on_grammatical_gender_no_lexical_first_formative','inherited_base_no_overt_lexical_first_formative','lexical_reading_with_grammatical_reflexive_no_lexical_first_formative','ordinary_grammatical_active_participle_no_lexical_first_formative'):
                raise ValueError('base role overclaim '+i)
            if i in bound:
                # The older diagnostic was a provisional hold, not an owner decision.
                # Supersede only that exact scope under the reviewed source packet pin.
                if (role_packet.name, i, bound[i], provenance.get(i)) != (
                    'es-four-final-base-role.jsonl.gz',
                    's642:membership:62e81b19765c37213650f7e5b8c96e72227919e08dd903d13adb9fed92d94211',
                    'stage643:model:grad:es:native-suffix:denominal_lexical_feminine:-a',
                    'a4612c168c59948a2b4877c35d7ace9ab6511e1abc6e1d838f3b0c99863b38e0'):
                    raise ValueError('base role scope changed '+i)
                continue
            base_role[i]=d
    gated=set(receipt.get('reviewed_inherited_base_non_derivative_scopes',[]))
    archive_base=set()
    reviewed_grammatical_scopes=0
    if 'et11:membership:8369' in gated:
        rank_gate=a.rank_role_gate or Path(__file__).with_name('exact-inherited-role-methodology-review.json.gz')
        if digest(rank_gate)!=receipt['inputs']['inherited_role_gate']:raise ValueError('rank archive role gate changed')
        review=json.loads(gzip.decompress(rank_gate.read_bytes()))
        reviewed_grammatical_scopes={'stage643-inherited-role-methodology-review/3':4,
                                     'stage643-inherited-role-methodology-review/4':5,
                                     'stage643-inherited-role-methodology-review/5':6,
                                     'stage643-inherited-role-methodology-review/6':7}.get(review['schema'],0)
        d,=[x for x in review['exact_scope_reviews']
            if x.get('authority')=='previous_admitted_archive_scope']
        i=d['scope']; x=prior[i]
        if ((i,x['word'],x['lexeme_id'],x['sense_id'],x['family_id'],x['language'],x['status'],x['source_status'])!=
            ('et11:membership:8369','nourrir',d['lexeme'],d['sense'],d['family'],'fr','working_included','confirmed')
            or x['gloss']!=d['archive_gloss'] or x['locator']!=d['archive_locus']
            or hashlib.sha256(canon(x).encode()).hexdigest()!=d['archive_identity_payload_sha256']
            or i in special or i in bound or not d['preserve_membership'] or d['model_assignment'] is not None):
            raise ValueError('archival base role owner or identity changed')
        archive_base.add(i)
    if gated and (len(gated)!=38+len(archive_base)+reviewed_grammatical_scopes or not gated<=set(base_role)|archive_base or set(impact)&gated):
        raise ValueError('rank-only inherited base scope mismatch')
    work=[];campaigns=collections.defaultdict(list);counts=collections.Counter();sources=collections.defaultdict(list)
    for r in jsonrows(a.queue):
        i=r['id'];f=r['family'];l=r['language'];lex=r['lexeme'];x=(intake.get(i) or prior.get(i)) if r['authority']=='fixed_642_intake' else (prior.get(i) or intake.get(i));rating=impact.get(i)
        if i in bound:raise ValueError('stale residual scope '+i)
        if x and (x.get('family_id') or x.get('family'),x['language'],x['word'],x['lexeme_id'])!=(f,l,r['word'],lex):
            raise ValueError('residual identity mismatch '+i)
        historical_loci=list(loci(x))
        for z in historical_loci:sources[(z[0],z[1],z[2],z[3])].append(i)
        if r['protected'] or i in special: blocker='protected_model_review'
        elif i in base_role or i in archive_base: blocker='base_role_proven_model_gate_not_changed'
        elif not x: blocker='scope_identity_missing'
        elif historical_loci: blocker='first_formation_at_exact_source_locus'
        else: blocker='first_formation_archive_article_bridge'
        possible=[] if not rating else [m for m in r['competitive_models'] if m in by_model]
        state=('alias_or_special' if rating is None else 'may_change_finite_winner' if rating['open'] else
               'no_comparable_existing_model' if rating['no_comparison'] else 'dominated_within_compared_finite_models')
        if lex in lexical and not lexical[lex][2].get('conflicts'):
            lo,hi,payload=lexical[lex]
        else:
            lo,hi,payload=0,100,{}
        if i in gated:state='reviewed_inherited_base_not_a_derivative_competitor'
        frequencies={'F_lexeme':[lo,hi],'scope_ceiling':r['F_upper'],
                     'IPM_source_points':sum(v[0]==v[1] for v in payload.get('IPM',{}).values()),
                     'IPM_source_uncertain':sum(v[0]!=v[1] for v in payload.get('IPM',{}).values())}
        z=dict(scope=i,word=r['word'],family=f,language=l,authority=r['authority'],
               lexical_identity=lex,sense=x.get('sense_id') if x else None,blocker=blocker,protected=r['protected'],
               exact_article_loci=historical_loci,existing_model_ids=possible,existing_model_list_complete=False,
               membership_admitted_to_experiment=True,finite_comparison=state,finite_comparison_counts=rating,
               possible_top_five_effect=('not_a_derivative_competitor' if i in gated else 'not_excluded_globally'),
               frequencies=frequencies,retained_for_full_index=True)
        counts[blocker]+=1;work.append(z)
        if blocker not in ('protected_model_review','scope_identity_missing','base_role_proven_model_gate_not_changed'):campaigns[l,f].append(z)
    result=[]
    for (l,f),rr in campaigns.items():
        ll={(z[0],z[1],z[2],z[3]) for x in rr for z in x['exact_article_loci']}
        reused=sum(1 for k in ll if len(set(sources[k]))>1)
        opened=sum((x['finite_comparison_counts'] or {}).get('open',0) for x in rr)
        keyed=sum(bool(x['exact_article_loci']) for x in rr)
        # One exact request per shared source article, or one route discovery per archived head.
        cost=max(1,len(ll)+len(rr)-keyed)
        result.append(dict(language=l,family=f,unresolved=len(rr),known_article_cases=keyed,
                           shared_loci=reused,open_comparisons=opened,request_cost_estimate=cost,
                           priority=round((len(rr)+0.4*keyed+0.12*opened+0.6*reused)/cost,5)))
    result.sort(key=lambda t:(-t['priority'],-t['unresolved'],t['language'],t['family']))
    a.out.mkdir(parents=True,exist_ok=False)
    (a.out/'work.jsonl.gz').write_bytes(gzip.compress((''.join(canon(x)+'\n' for x in sorted(work,key=lambda z:z['scope']))).encode(),mtime=0))
    plan={'queue_rows':len(work),'counts':dict(counts),'campaigns':result,'work_sha256':digest(a.out/'work.jsonl.gz'),
          'shared_article_requests':[list(k)+[sorted(set(v))] for k,v in sorted(sources.items()) if len(set(v))>1],
          'index_sha256':receipt['inputs']['index'],'stage_complete':False,'admission_changes':0}
    if gated:
        assert sum(x['finite_comparison']=='reviewed_inherited_base_not_a_derivative_competitor' for x in work)==len(gated)
        plan['reviewed_non_derivative_scopes_kept_in_index']=len(gated)
        plan['archival_base_roles_kept_in_index']=sorted(archive_base)
    (a.out/'plan.json').write_text(json.dumps(plan,sort_keys=True,ensure_ascii=False,indent=2)+'\n')
    print(canon({'counts':dict(counts),'queue_rows':len(work),'campaigns':result[:12]}))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('index','owner','queue','rank','out'):
        p.add_argument('--'+n,required=True,type=Path)
    p.add_argument('--base-role',type=Path,action='append')
    p.add_argument('--rank-role-gate',type=Path)
    main(p.parse_args())
