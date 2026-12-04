"""Apply the pinned membership-only experimental overlay. Never modifies the input DB."""
import argparse, collections, gzip, hashlib, json, os, pathlib, shutil, sqlite3, tempfile

HERE=pathlib.Path(__file__).resolve().parent

def sha(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def canonical(r): return json.dumps(r,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def digest(r): return hashlib.sha256(canonical(r).encode()).hexdigest()
def read_rows(path):
    with gzip.open(path,'rt',encoding='utf-8') as f: return [json.loads(l) for l in f]

def packet(path):
    path=pathlib.Path(path); receipt=json.loads((path/'stage642-membership-integration-receipt.json').read_text())
    for name,pin in receipt['registry_files'].items():
        if sha(path/name)!=pin: raise ValueError('packet source-lock mismatch: '+name)
    e=read_rows(path/'stage642-membership-evidence-ledger.jsonl.gz'); d=read_rows(path/'stage642-membership-decisions.jsonl.gz'); m=read_rows(path/'stage642-experimental-memberships.jsonl.gz'); q=read_rows(path/'stage642-development-membership-queue.jsonl.gz'); g=json.loads((path/'stage642-archive-group-transitions.json').read_text()); owner=json.loads((path/'stage642-membership-owner-and-bindings.json').read_text())
    validate(receipt,e,d,m,q,g)
    return receipt,e,d,m,q,g,owner

def validate(r,e,d,m,q,g):
    ei={x['id']:x for x in e}; di={x['id']:x for x in d}; mi={x['id']:x for x in m}
    if len(ei)!=len(e) or len(di)!=len(d) or len(mi)!=len(m):raise ValueError('duplicate evidence, decision or membership ID')
    if set(ei)!={i for x in d for i in x['evidence_ids']}:raise ValueError('orphan or missing evidence')
    if {x['membership_id'] for x in d if x['status']=='admitted_experimental'}!=set(mi):raise ValueError('decision/membership mismatch')
    for x in e:
        if x['id']!='s642:evidence:'+digest(x['ref']) or digest(x['record'])!=x['ref']['row_sha256']:raise ValueError('evidence identity drift')
        if r['source_pins'].get(x['ref']['file'])!=x['ref']['file_sha256']:raise ValueError('unknown source pin')
    seen=set()
    for x in m:
        y=di[x['decision_id']]
        if y['status']!='admitted_experimental' or y['membership_id']!=x['id'] or y['evidence_ids']!=x['evidence_ids']:raise ValueError('incorrect decision link')
        if (x['family'],x['language'],x['word'])!=(y['family'],y['language'],y['word']):raise ValueError('decision identity drift')
        if x['frequency_state']!='unassessed' or x['model_state']!='unassessed' or x['production'] or x['canonical_id'] is not None:raise ValueError('unapproved frequency, model or global canonical promotion')
        key=(x['family'],x['lexeme_id'],x['sense_id'])
        if key in seen:raise ValueError('duplicate membership identity')
        seen.add(key)
        if x['id'].startswith('s642:'):
            if len(x['source_loci'])!=1 or not x['pos']:raise ValueError('missing exact source scope')
            l,ed,line,raw,slot=x['source_loci'][0];head='s642:head:'+digest([l,ed,line,raw,x['pos']]);sid='s642:sense:'+digest([head,slot]);lid='s642:lexeme:'+digest([head,x['word']]);mid='s642:membership:'+digest([x['family'],lid,sid])
            if (head,sid,lid,mid)!=(x['lexical_head_id'],x['sense_id'],x['lexeme_id'],x['id']):raise ValueError('source-scope ID drift')
    if len({x['archived_scope'] for x in q})!=len(q):raise ValueError('duplicate queue scope')
    by=collections.defaultdict(list)
    for x in q:
        by[x['archive_group']].append(x)
        if (x['status']=='admitted_experimental')!=(x['archived_scope'] in mi):raise ValueError('incorrect queue status')
    if len(g)!=len(by) or set(by)!={x['old_model'] for x in g}:raise ValueError('group loss')
    for x in g:
        rs=by[x['old_model']];n=sum(y['status']=='admitted_experimental' for y in rs)
        if (x['total_retained'],x['admitted'],x['unresolved'])!=(len(rs),n,len(rs)-n):raise ValueError('group count drift')
    if (len(e),len(m),len(q))!=(r['source_evidence_rows'],r['experimental_memberships'],r['development_queue_scopes']):raise ValueError('receipt count drift')
    if r['protected_labels_accessed'] or r['production_changed'] or r['frequency_or_models_assigned']:raise ValueError('prohibited packet authority')

def apply(base,out,folder=HERE):
    base=pathlib.Path(base).resolve();out=pathlib.Path(out).resolve()
    if base==out or out.exists():raise ValueError('output must be a new independent database')
    r,e,d,m,q,g,owner=packet(folder)
    if sha(base)!=r['base_sha256']:raise ValueError('base source-lock mismatch')
    out.parent.mkdir(parents=True,exist_ok=True);fd,tmp=tempfile.mkstemp(prefix=out.name+'.',dir=out.parent);os.close(fd)
    try:
        shutil.copyfile(base,tmp)
        with sqlite3.connect(tmp) as db:
            prior=db.execute('SELECT count(*),coalesce(sum(working_membership),0) FROM effective_decision').fetchone()
            prior_view=db.execute("select sql from sqlite_master where name='effective_decision' and type='view'").fetchone()[0]
            prior_tables={name:db.execute('select count(*) from '+name).fetchone()[0] for name in ('catalog_decision','owner_decision','owner_confirmed_membership','archival_diagnostic','spelling_frequency')}
            # Exact IDs only; do not read held validation rows or scores.
            for x in m:
                if db.execute('select 1 from effective_decision where id=?',(x['id'],)).fetchone():raise ValueError('existing decision collision')
                if x['id'].startswith('et11:'):
                    a=db.execute("select language,word,lexeme_id,sense_id,family,payload from archival_diagnostic where id=? and split='development'",(x['id'],)).fetchone()
                    if not a or a[:4]!=(x['language'],x['word'],x['lexeme_id'],x['sense_id']):raise ValueError('archive identity drift')
                    if a[4] and a[4]!=x['family']:raise ValueError('archive family drift')
            for x in q:
                a=db.execute("select model_id,language,word,lexeme_id,sense_id from archival_diagnostic where id=? and split='development'",(x['archived_scope'],)).fetchone()
                if a!=(x['archive_group'],x['language'],x['word'],x['lexeme'],x['sense']):raise ValueError('queue identity drift')
            db.executescript('''BEGIN IMMEDIATE;
CREATE TABLE stage642_membership_evidence(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE stage642_membership_decision(id TEXT PRIMARY KEY,status TEXT NOT NULL,payload TEXT NOT NULL);
CREATE TABLE stage642_experimental_membership(id TEXT PRIMARY KEY,family TEXT NOT NULL,language TEXT NOT NULL,word TEXT NOT NULL,lexeme_id TEXT NOT NULL,sense_id TEXT NOT NULL,lexical_head_id TEXT NOT NULL,decision_id TEXT NOT NULL REFERENCES stage642_membership_decision(id),payload TEXT NOT NULL,UNIQUE(family,lexeme_id,sense_id));
CREATE TABLE stage642_membership_queue(id TEXT PRIMARY KEY,status TEXT NOT NULL,payload TEXT NOT NULL);
CREATE TABLE stage642_group_transition(id TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE TABLE stage642_membership_authority(key TEXT PRIMARY KEY,payload TEXT NOT NULL);
CREATE INDEX stage642_member_family_language ON stage642_experimental_membership(family,language,word);
''')
            db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in e]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in d]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in m]);db.executemany('insert into stage642_membership_queue values (?,?,?)',[(x['archived_scope'],x['status'],canonical(x)) for x in q]);db.executemany('insert into stage642_group_transition values (?,?)',[(x['old_model'],canonical(x)) for x in g]);db.executemany('insert into stage642_membership_authority values (?,?)',[('owner_and_bindings',canonical(owner)),('receipt',canonical(r))])
            # The original decision view is unchanged; the experimental consumer uses an explicit overlay view.
            db.execute('''CREATE VIEW stage642_effective_decision AS SELECT * FROM effective_decision UNION ALL SELECT id,family,language,word,json_extract(payload,'$.gloss'),'eligible','stage642_documentary_experimental',NULL,1,payload,'stage642' FROM stage642_experimental_membership''')
            db.execute('''CREATE VIEW stage642_model_frequency_handoff AS SELECT id,family,language,word,lexeme_id,sense_id,lexical_head_id,decision_id,payload FROM stage642_experimental_membership''')
            after=db.execute('select count(*),coalesce(sum(working_membership),0) from stage642_effective_decision').fetchone()
            if after!=(prior[0]+len(m),prior[1]+len(m)):raise ValueError('integration count drift')
            if prior_view!=db.execute("select sql from sqlite_master where name='effective_decision' and type='view'").fetchone()[0]:raise ValueError('prior view changed')
            if prior_tables!={name:db.execute('select count(*) from '+name).fetchone()[0] for name in prior_tables}:raise ValueError('prior table count drift')
            db.commit()
            if db.execute('pragma quick_check').fetchall()!=[('ok',)]:raise ValueError('SQLite quick_check failed')
        if sha(base)!=r['base_sha256']:raise ValueError('base changed')
        os.replace(tmp,out)
        return {'previous_effective_decisions':prior[0],'previous_working_memberships':prior[1],'experimental_effective_decisions':after[0],'experimental_working_memberships':after[1],'new_membership_rows':len(m),'prior_tables_unchanged':True,'quick_check':'ok','base_unchanged':True,'production_changed':False}
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--base',required=True);ap.add_argument('--out',required=True);ap.add_argument('--packet-dir',default=HERE);a=ap.parse_args();print(json.dumps(apply(a.base,a.out,a.packet_dir),sort_keys=True))
