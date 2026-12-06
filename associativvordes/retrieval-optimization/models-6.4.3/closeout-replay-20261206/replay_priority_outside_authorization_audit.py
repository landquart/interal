#!/usr/bin/env python3
"""Frozen read-only campaign join. No candidate promotion from spelling, POS or source proximity."""
import collections as C
import gzip, hashlib, json, re, sqlite3, sys, unicodedata as U, zipfile
from pathlib import Path

R, O, S, P, OUT = map(Path, sys.argv[1:])
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
LOCKS={
 'index': (R/'index.sqlite','e2eca735f057f5fcc14e8a7a2dd7ed07dff1917937d08e2e04094f8e4fd150c0'),
 'working_queue': (R/'plan/work.jsonl.gz','bb16404a1951c682e684f1af3a1d93ab41f869a1b4f5132959308cea84c38033'),
 'remaining': (R/'remaining.jsonl.gz','e85bcae29469304722fd95129bcf8a7b4a0916858b54388258f4fda05cc1f86a'),
 'owner': (O,'dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'),
 'archive': (S/'gh-15334035661.zip','8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1'),
 'campaign': (S/'provenance-raw/campaign137-exact-outside-overlaps.jsonl.gz','32107cac1b2f8599223cf8231a4cd2716822a9812ce7bdcda1d7469b3b7ee5e2'),
 'scope_negative': (P/'owner-exact-model-decisions-20261203-exclusions.jsonl.gz','79077bfd6ed879e658cb65ce017af5a0fdc38785654f5ea56c2aee9521d804d4'),
 'rank_negative': (P/'owner-exact-model-decisions-20261203-derivative-rank-exclusions.jsonl.gz','e33ab41368ad7b095c33e056861fe7c7ad91c1a1a480b0774593c78e07901f20'),
 'manual_rulings': (P/'membership-manual-decisions-20261203.json','5f898c65dc78fa2ee79e1c31c034a96fd452b0a2234ac3e2d5c820a7762851d6'),
}
for key,(p,pin) in LOCKS.items():
    if sha(p)!=pin: raise ValueError(f'Lock mismatch: {key}')
def rows(p):
    with gzip.open(p,'rt') as f:yield from map(json.loads,f)
def db(p):return sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
def nfc(w):return U.normalize('NFC',w)
def broad(l,w):return l,nfc(w).casefold()
def key(l,f,m,w,p):return l,f,m,nfc(w),p
def serial(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
POS={'N':'noun','V':'verb','A':'adj','J':'adj','R':'adv','D':'adv','NOUN':'noun','VERB':'verb','ADJ':'adj','ADV':'adv','noun':'noun','verb':'verb','adj':'adj','adv':'adv'}
TIER='P1_separate_declared_upstream_or_multi_edition_open_research'
campaign=[r for r in rows(LOCKS['campaign'][0]) if r['priority']==TIER]
assert len(campaign)==107
keys={key(*(r[k] for k in ('language','family','model','word','pos'))) for r in campaign}
assert len(keys)==107
leadwords={broad(r['language'],r['word']) for r in campaign}
# Compound exact key uses normalized spelling only to locate a scoped lexical identity.
# Only authorization attached to exact lexeme and sense IDs plus same family and
# pinned exact articles (not the same POS alone) could bridge such a prefilter.
loci=C.defaultdict(list); raw_loci=C.defaultdict(list)
for i,r in enumerate(campaign,1):
    for lane in r['documentary_lanes']:
        for source in lane['source_loci']:
            locus=source['source_sha256'],source['line']
            loci[locus].append(i)
            for slot in source['exact_slots']:
                raw_loci[*locus,source['raw_sha256'],slot].append(i)
scanned=C.Counter(); surface=C.defaultdict(set); cov=C.defaultdict(set)
def scan(table,l,w,id,*rest):
    scanned[table]+=1
    if w and broad(l,w) in leadwords:
        surface[table].add((l,nfc(w),str(id),tuple(rest)))
def coordinate(s,mark):
    if s in loci:
        cov[mark].add(s)
cur=db(LOCKS['index'][0]); own=db(O)
current={}
for mid,language,word,f,lex,sense,model in cur.execute('SELECT m.id,m.language,x.word,m.family,m.lexeme_id,m.sense_id,b.model_id FROM membership m JOIN lexical_identity x ON x.id=m.lexeme_id LEFT JOIN binding b ON b.membership_id=m.id'):
    current[mid]=(f,language,lex,sense,model,word)
    scan('replay_membership',language,word,mid,f,lex,sense,model)
for i,l,w in cur.execute('SELECT id,language,word FROM lexical_identity'):
    scan('replay_lexical_identity',l,w,i)
for id,p in cur.execute('SELECT id,payload FROM intake_identity'):
    j=json.loads(p)
    assert id==j['id'] and j['lexeme_id'] and j['sense_id'] and j['family']
    scan('fixed_642_intake',j['language'],j['word'],id,j['family'],POS.get(j.get('pos','')),j['lexeme_id'],j['sense_id'])
    for a in j.get('source_loci',[])+j.get('source_aliases',[]):
        if isinstance(a,dict):
            if not all(k in a for k in ("response_sha256","line","raw_sha256","slot")):
                scanned["intake_publisher_entry_loci_without_JSON_slot"]+=1; continue
            pin,line,rawdigest,slot=(a[k] for k in ("response_sha256","line","raw_sha256","slot")); scanned["intake_dictionary_loci"]+=1
        else:
            ed,pin,line,rawdigest,slot=a; scanned["intake_tuple_loci"]+=1
        coordinate((pin,line),'intake_archive_coordinate_only')
        if (pin,line,rawdigest,slot) in raw_loci:
            cov['intake_exact_article_slot'].add((pin,line,rawdigest,slot,id))
for id,p,b in cur.execute('SELECT id,payload,protected FROM residual'):
    j=json.loads(p)
    scan('replay_special_protected' if b else 'replay_special_ordinary',j.get('language'),j.get('word'),id)
for j in rows(LOCKS['working_queue'][0]):
    scan('replay_worklist',j['language'],j['word'],j['scope'],j['family'],j['lexical_identity'],j['sense'])
for j in rows(LOCKS['remaining'][0]):
    scan('replay_remaining',j['language'],j['word'],j['id'],j['family'],j.get('lexeme'))
for i,status,canon,p in cur.execute('SELECT scope,status,canonical_binding,payload FROM owner_model_resolution'):
    j=json.loads(p); scope=j.get('original_owner_membership',{})
    scan('replay_39_owner_resolution',j.get('language',scope.get('language')),j.get('word',scope.get('word')),i,status,canon)
for table,wcol in (('owner_entry','word'),('owner_confirmed_membership','word'),('catalog_decision','lemma'),('prior_decision','word'),('archival_diagnostic','word')):
    for i,l,w in own.execute(f'SELECT id,language,{wcol} FROM {table}'):
        scan('owner_'+table,l,w,i)
for key_name in ('scope_negative','rank_negative'):
    for j in rows(LOCKS[key_name][0]):
        scan(key_name,j['language'],j['word'],j['archive_id'],j['family'])
for j in json.loads(LOCKS['manual_rulings'][0].read_bytes()):
    for w in j['words']:
        scan('manual_rulings',j['language'],w,j.get('family',j.get('families')),j['verdict'])
PATT=re.compile(r'@([0-9a-f]{64}):(\d+)')
with zipfile.ZipFile(LOCKS['archive'][0]) as z:
    for dn in ('archive_quarantine','development','internal_validation'):
        prefix='projections/'+dn+'/'
        with z.open(prefix+'source_rows.jsonl') as f:
            for a in map(json.loads,f):
                d=a['raw']; l,w=d['language'],d['word']
                scan(dn+'_source_rows',l,w,a['membership_id'],d['family'],POS.get(d['pos']),d['sense'])
                for field in ('same_pos_refs','matching_gloss_refs','review13_sources','target_sources'):
                    for pin,line in PATT.findall(d.get(field) or ''):
                        coordinate((pin,int(line)),'archival_source_pin_line_only')
        # Original versus lemma-candidate checked separately. Neither substitutes
        # for the original stable archived lexeme or sense ID.
        with z.open(prefix+'lexemes.jsonl') as f:
            for a in map(json.loads,f):
                scan(dn+'_lexeme_original',a['language'],a['original_spelling'],a['id'],POS.get(a.get('pos')))
                scan(dn+'_lemma_candidate',a['language'],a['lemma_candidate'],a['id'],POS.get(a.get('pos')))
# No exact compound join is possible if no optional prefilter or exact source
# intersection. Fail closed if a newer/different input ever returns candidates.
assert not surface, {t:sorted(v) for t,v in surface.items()}
assert not cov, {t:sorted(v) for t,v in cov.items()}
OUT.mkdir(parents=True,exist_ok=True)
data=OUT/'campaign107-replay149-scope-audit.jsonl.gz'
status_counts=C.Counter(); model_exists={i:(f,l) for i,f,l in cur.execute('SELECT id,family,language FROM model')}
with data.open('wb') as f,gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as g:
    for n,r in enumerate(campaign,1):
        a=[]
        for witness in r['morphology_witnesses']:
            loc=witness['locator']
            sid=loc.get('anchor_scope') or loc.get('anchored_scope')
            resolved=current.get(sid)
            state='anchor_not_in_current_binding'
            if resolved:
                f,l,lex,sense,model,word=resolved
                assert broad(l,word) not in leadwords or l==r['language'] and word!=r['word']
                state='same_family_model_distinct_lexeme_anchor' if (f,l,model)==(r['family'],r['language'],r['model']) else 'anchor_scope_model_dimensions_or_alias_differ'
            status_counts[state]+=1
            a.append({'anchor_scope':sid,'current_anchor_join':resolved,'state':state})
        event={'campaign_order':n,'campaign_row_sha256':hashlib.sha256(serial(r).encode()).hexdigest(),
               'language':r['language'],'family':r['family'],'model':r['model'],'word':r['word'],'pos':r['pos'],
               'present_model':model_exists.get(r['model'])==(r['family'],r['language']),
               'result':'no_authorized_lexeme_POS_sense_membership_identity_in_frozen_intake_or_archives',
               'scope_matches':[], 'membership_or_binding_changed':False,
               'morphology_anchor_only':a,'documentary_lanes':r['documentary_lanes'],'morphology_witnesses':r['morphology_witnesses']}
        g.write((serial(event)+'\n').encode())
receipt={
 'schema':'stage643.frozen-campaign-107-replay149.scope-bridge-audit.v1',
 'input_sha256':{k:v[1] for k,v in LOCKS.items()},
 'audited_rows':len(keys),'distinct_surface_lookups':len(leadwords),
 'by_language':dict(C.Counter(r['language'] for r in campaign)),
 'pinned_documentary_source_files':len({pin for pin,line in loci}),
 'distinct_documentary_article_coordinates':len(loci),'distinct_documentary_exact_article_slots':len(raw_loci),
 'inventory_rows_scanned':dict(scanned),'model_anchor_morphology_witness_counts':dict(status_counts),
 'confirmed_authorized_model_reuse':0,'unanchored_scope_leads':len(keys),
 'already_bound_lexical_leads':0,'declined_or_protected_lexical_leads':0,
 'wide_spelling_prefilter_matches':0,'exact_intake_article_slot_matches':0,'archival_source_pin_line_matches':0,
 'additions_to_memberships_or_models':0,'proof_added_to_known_scope':0,
 'global_inventory_closed':False,'scope_audit_sha256':sha(data)
}
(OUT/'campaign107-replay149-scope-receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2)+'\n')
print(json.dumps(receipt,ensure_ascii=False,sort_keys=True,indent=2))
