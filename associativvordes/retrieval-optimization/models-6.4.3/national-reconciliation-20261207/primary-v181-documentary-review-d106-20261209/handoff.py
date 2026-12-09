#!/usr/bin/env python3
"""Materialize exact new-family formation candidates in a standalone sidecar.

No canonical model identifier, lexeme identifier, admission, or ranking is written.
The input archive is read-only. Counted V181 acceptance remains independent.
"""
import argparse,hashlib,json,sqlite3
from pathlib import Path
p=argparse.ArgumentParser()
for n in ('checkpoint','registry','output','db','supplement'):
    p.add_argument('--'+n,type=Path,required=True)
a=p.parse_args()
pins={'authority':'5672f9ec2f27969ba6a2b22a9184f12d6ff91c51edff7d101587e06f1b89bb50',
      'd88':'0c32739ad90d131b509d44b4eb80d2382656b063a3a49a97926db8621ae81a63',
      'd89':'43171a91a9d9719e551b33538269aaecf9f07a6095d595591781dd193cd4426f',
      'd93':'a64650a4f58ff3f02f45a890a42caf2722659d80a51cfe767d9b65228eba0a73',
      'd94de':'eda20d8eb4724a3498b472a779135df54e546183221aea419339eac1c953bb3f',
      'd95':'444471f14ecf6d9a773b12bfae0f71f60e2436efd98bce2dccfde299487e4f6c',
      'registry':'a04bd1575730bebcbf0519b10e94eb10636cf00a833d22f9726ed16ca3b0a8ad'}
def can(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def hashbytes(s):return hashlib.sha256(s).hexdigest()
def file_sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
pins['supplement']='fda53f18239ab9f2858e3221551c672200126dae2492fea11190a48f8915aead'
def xfile(k):
    if k=='supplement':return a.supplement
    return a.registry if k=='registry' else a.checkpoint/(k+'.json')
for k,h in pins.items():
    if file_sha(xfile(k))!=h:raise ValueError('input changed: '+k)
def load(k):return json.loads(xfile(k).read_bytes())
def s_key(s):return [s['family'],s['census_key'],s['source']]
def exact(ids,key):return tuple(key[2][1:3]) in ids
authority={can(k):ent['dependency_batch'] for ent in load('authority') for k in ent['exact_keys']}
st,=[x for x in load('d88') if x['dependency']=='en_st_stabulum']
unstable,=[x for x in load('d89') if x['scope']['source'][1:3]==[44482,0]]
pon,=[x for x in load('d95') if x['reference']=='Präposition']
frag_ids={(485358,0)}
frag,=[x for x in authority if exact(frag_ids,json.loads(x))]
frag=json.loads(frag)
if unstable['attestation']!='independent_exact_verbal_ing_form' or s_key(unstable['scope']) not in [s_key(r) for r in st['scopes']]:
    raise ValueError('equine verb archive did not match existing exact key')
if len(pon['exact_scope_keys'])!=2 or len(st['scopes'])!=8:
    raise ValueError('unexpected exact batch')
specs=[
    ('et11:family:st','en','Latin stabulum','-bulum deverbal place noun', 'stāre → stabulum → Old French stable → English shelter noun and continuing compounds',
     [s_key(x) for x in st['scopes']],st['sources'],['stabulum']),
    ('et11:family:pon','de','Latin praepositio / praeponere','prae- independent anterior prefix','praeponere → praepositio → German Präposition',
     pon['exact_scope_keys'],pon['external_sources'],['praepositio','praeponere']),
    ('et11:family:frag','en','Latin infringere, infractus','in- directional/intensifying, not privative','infringere / infractus → English infract (verb) → infractible',
     [frag],['https://upload.wikimedia.org/wikipedia/commons/1/14/The_Century_dictionary_-_an_encyclopedic_lexicon_of_the_English_language_%28IA_centurydictipt1100whituoft%29.pdf#page=111',
             'https://atlas.perseus.tufts.edu/dictionaries/entry/urn%3Acite2%3Ascaife-viewer%3Adictionary-entries.atlas_v1%3Alat.ls.perseus-eng2-n23308/',
             'https://archive.org/details/cu31924027443393/page/752/mode/2up'],['infringere','prefix:direction:in'])]
supp=load('supplement')
for s in supp['formation_candidates']:
    specs.append((s['family'],s.get('language','en'),s['pivot'],s['formative'],s['chain'],s['keys'],s['source_urls'],s['collisions']))
supp_scopes={can(k): s['scope_notes'][str(k[2][2])] for s in supp['formation_candidates'] for k in s['keys']}
for held in supp['held_without_candidate']:
    if held['key'] not in load('d95')[held['d95_row']]['exact_scope_keys']:
        raise ValueError('hold did not match earlier proof')
# Preserve the normative experiment registry entirely. This new SQLite file has no core index tables.
reg=sqlite3.connect(a.registry.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
if a.db.exists():raise ValueError('output already exists, not overwritten')
draft=sqlite3.connect(a.db)
draft.executescript('''PRAGMA foreign_keys=ON;
CREATE TABLE hypothesis(draft_key TEXT PRIMARY KEY, family TEXT NOT NULL, language TEXT NOT NULL, payload TEXT NOT NULL) WITHOUT ROWID;
CREATE TABLE scoped_evidence(exact_key TEXT PRIMARY KEY, draft_key TEXT NOT NULL REFERENCES hypothesis(draft_key), payload TEXT NOT NULL) WITHOUT ROWID;''')
st_first={can(s_key(s)):s for s in st['scopes']}
# These two verbal actions are attested as inflected or action-noun forms; do not claim independent bare-token attestations.
shared_d93=load('d93')['targets']
shared_de=load('d94de')
review=[]
with draft:
    for fam,lang,pivot,form,chain,keys,urls,collisions in specs:
        rid='candidate:'+hashbytes(can([fam,lang,pivot,form]).encode())
        old=[[x,hashbytes(y.encode())] for x,y in reg.execute('SELECT id,payload FROM model WHERE family=? AND language=? ORDER BY id',(fam,lang))]
        if not old or any(q.casefold() in x.casefold() for x,_ in old for q in collisions):
            raise ValueError('possible duplicate registry model, do not draft blindly')
        if fam=='et11:family:st' and dict(old)!=st['existing_registry_hashes']:
            raise ValueError('registry documentary lineage not identical')
        if fam=='et11:family:frag':
            old_negative=json.loads(reg.execute("SELECT payload FROM membership WHERE id='et11:membership:4495'").fetchone()[0])
            if old_negative['gloss']!='Not broken or fractured; unharmed; whole.' or old_negative['documented_model']!='stage643:model:frag:en:prefix:negative:in':
                raise ValueError('negative anchor changed')
        payload={'draft_key':rid,'family':fam,'language':lang,'pivot':pivot,'first_formative_proposal':form,'formation':chain,
                 'canonical_model_id':None,'is_admitted':False,'collision_check_registry_payload_hashes':old,'formation_sources':urls}
        draft.execute("INSERT INTO hypothesis VALUES (?,?,?,?)",(rid,fam,lang,can(payload)))
        for k in sorted(keys,key=can):
            k0=can(k); h=k[2][1]
            if k0 not in authority or k[0]!=fam:raise ValueError('unverified exact external key')
            notes=[]
            role='formation_evidence_only_pending_admission_and_registry'
            fr=None
            extra_sources=[]
            if k0 in supp_scopes:
                notes=supp_scopes[k0]
            elif fam=='et11:family:st':
                notes=[st_first[k0]['exact_scope_finding']]
                if h==44482:
                    notes=[unstable['evidence'][0]['effect'], 'The independently attested reversative verb is not the fixed-state adjective; no independently verified bare token is asserted.']
                    extra_sources=[unstable['evidence'][i]['url'] for i in (0,2)]
                if h==297276:
                    notes.append('The attested inflected/action-noun rail form shows the later out- modifier; no separately verified bare-token citation is asserted.')
                    extra_sources=['https://tfl.gov.uk/api/document/ttn13226piccadillyline.pdf?id=3deffde2-92e6-4e06-b780-7fe50880a62d&type=document#page=4']
                for w in ('stableman','stableyard'):
                    if k in shared_d93[w]['exact_possible_reading_keys']:
                        fr={'exact_model_not_admitted':True,'raw_documentary_noun_bound_previously_verified':shared_d93[w]['IPM_interval'],'model_frequency_transfer':False}
                if h==307646:fr={'source_group':'BNC stablemate pooled noun only; never two copies of one noun bound','model_frequency_transfer':False}
            elif fam=='et11:family:pon':
                notes=['Kinne establishes the borrowed German head; IDS independently distinguishes the two exact grammatical scope boundaries.',
                      'Historical glosses Voranstellung and Verhältniswort are not copied as the two archived modern distinctions.']
                fr={'common_head_upper_DLEX_only':shared_de['other_verified_singleton_spelling_aggregate_parity']['präposition']['source_only_spelling_upper'],
                    'model_frequency_transfer':False,'sense_frequency':None}
            else:
                notes=['The Century explicitly derives the adjective from the transitive infract verb plus -ible. The opposite privative adjective is explicitly separate.',
                       'Worcester attests the breakable reading independently. No BNC approved numeric row was found.']
            row={'archive_exact_key':k,'unresolved_dependency':authority[k0],'draft_key':rid,'status':role,
                 'evidence_summary':notes,'exact_scope_additional_sources':extra_sources,'source_frequency_hint_only':fr,
                 'review_required':['exact membership and deformation gate','no protected decisions overridden',
                                    'independent registry authority','validate projection before integration'],
                 'canonical_member_id':None,'canonical_model_id':None,'added_to_existing_index':False}
            draft.execute("INSERT INTO scoped_evidence VALUES (?,?,?)",(k0,rid,can(row)))
        review.append(rid)
if draft.execute('PRAGMA integrity_check').fetchone()!=('ok',) or draft.execute('PRAGMA foreign_key_check').fetchall():
    raise ValueError('broken sidecar')
result=dict(schema='interal-v181-separate-new-formation-handoff/6',input_locks=pins,
            canonical_changes=False,counted_resolution=False,accepted_v181=499,remaining_v181=52,
            models_admitted=0,member_rows_added=0,protected_decisions_rewritten=0,
            hypotheses=[json.loads(t) for t, in draft.execute('SELECT payload FROM hypothesis ORDER BY draft_key')],
            scoped_evidence=[json.loads(t) for t, in draft.execute('SELECT payload FROM scoped_evidence ORDER BY exact_key')])
if len(result['hypotheses'])!=12 or len(result['scoped_evidence'])!=22:
    raise ValueError('wrong materialized count')
a.output.write_text(can(result)+'\n',encoding='utf-8')
draft.close()
reg.close()
print(12,22)
