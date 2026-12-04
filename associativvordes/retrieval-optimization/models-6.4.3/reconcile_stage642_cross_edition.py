"""Apply reviewed, exact source readings to existing heads; retain all prior history."""
import argparse, base64, collections, gzip, hashlib, json, os, pathlib, shutil, sqlite3, tempfile
from apply_stage642_memberships import canonical, digest, sha
from apply_stage642_intake_followup import load
from export_stage642_handoff import export

P = pathlib.Path(__file__).parent
BASE = '2fa49180f559a4cf3f2dbf710b39853895981cb18a3f573bd02071d965e907d3'
# Explicit editorial decisions at article slot level. No word-wide propagation.
REVIEW = {
 ('anim','desanimación',1): 'Absence of animation or enthusiasm in an event; extension of the documented desanimar/animar branch.',
 ('anim','desanimado',1): 'Unanimated event or meeting; same adjective of desanimar, extension from personal lack of ánimo to lack of animation.',
 ('form','formalidad',1): 'A procedural requirement or formality; formal as prescribed form.',
 ('form','formalidad',2): 'Prescribed procedure for a public act; formal as prescribed form.',
 ('form','formalidad',3): 'Solemnity and proper behavior; adherence to established forms, same formal branch.',
 ('form','informalidad',1): 'An informal thing/action/situation; concrete use of the quality of departing from established forms.',
 ('loc','localismo',0): 'Geographically restricted usage; local as belonging to a place.',
 ('regul','regularizar',1): 'Legalization makes something conform to rules; regular branch.',
 ('ten','detenimiento',0): 'Stopping or pausing oneself; exact detener branch, retaining ten.',
 ('ten','detenimiento',2): 'Stopping, interrupting, or arresting; exact detener branch, retaining ten.',
 ('ten','sostenimiento',1): 'Resources for sustaining oneself; concrete result of sostener.',
 ('ten','sostenimiento',2): 'Preservation or maintenance; same sostener branch.',
 ('ten','tenencia',1): 'Office of a teniente; position held; source explicitly derives tenencia from tener.',
 ('ten','tenencia',2): 'Office of a tenente; distinct named office as recorded in source; same tener branch.',
 ('ten','tenencia',3): 'Property and possessions; archaic extension of holding; preserve obsolete tag.',
 ('val','valedero',1): 'Archaic protective/supportive sense of the same adjective from valer; also used substantivally, not a separately established noun head.',
 ('val','valeroso',1): 'Effective or efficacious; same valer branch, meaning of force/effectiveness.',
 ('val','valeroso',2): 'Highly valued; direct valuation sense of valer; preserve rare tag.',
 ('val','valorar',1): 'Establish a price or value; exact valor branch.',
 ('val','valorar',2): 'Increase price or value; same valor branch; preserve rare tag.',
 ('val','valorar',3): 'Chemical quantitative determination, a technical extension of measurement of value; explicit valor etymology.',
 ('val','valorización',1): 'Levy on increased property value; explicit valorizar branch; preserve regional tag.',
 ('viv','sobreviviente',1): 'Survives a mortal danger; narrower dictionary reading of sobrevivir; nominal use retained as tag, not a new noun head.',
 ('viv','vivencia',1): 'Personal lived experience in phenomenology; explicit vivir formation.',
 ('viv','vivencia',2): 'Being alive; exact vivir meaning.'
}

def check(c, msg):
    if not c: raise ValueError(msg)

def read_capture(path, keys, expected):
    result = {}; h = hashlib.sha256()
    with gzip.open(path, 'rb') as f:
        for number, line in enumerate(f, 1):
            h.update(line); r = json.loads(line)
            if (r['language'], r['word']) not in keys or r['kind'] != 'kaikki_native' or r['status'] != 'captured': continue
            raw = base64.b64decode(r['raw_base64']); check(hashlib.sha256(raw).hexdigest()==r['sha256'], 'response bytes drift')
            lines = raw.splitlines()
            for a in r['articles']:
                b = lines[a['line']-1]; check(hashlib.sha256(b).hexdigest()==a['raw_sha256'] and json.loads(b)==a['article'], 'article drift')
                k = (r['language'], r['sha256'], a['line'], a['raw_sha256']); check(k not in result, 'duplicate capture')
                result[k] = (number, r, a)
    check(h.hexdigest()==expected, 'capture source-lock mismatch')
    return result

def plan(db, packet, capture):
    receipt, q, _, _, _, ledger = load(packet)
    pending = [(x['key'], y) for x in ledger for y in x.get('readings',[]) if y['status']=='held_additional_cross_edition_reading']
    check(len(pending)==len(REVIEW)==25, 'incomplete review universe')
    src = read_capture(capture, {(k[1], k[2]) for k,_ in pending}, receipt['source_capture_sha256'])
    decisions=[]; evidence=[]; members=[]; review_rows=[]
    seen=set()
    for (query,lang,word), y in pending:
        family=query.replace(':element:', ':family:'); loc=y['source_locus']; slot=loc[-1]
        key=(query.split(':')[-1],word,slot); check(key in REVIEW and key not in seen,'unexpected review key'); seen.add(key)
        check(lang=='es' and len(y['existing_ids'])==1,'unresolved head identity')
        headid=y['existing_ids'][0]
        a=db.execute('select payload from stage642_model_frequency_handoff where id=?',(headid,)).fetchone(); check(a,'missing active head')
        m=json.loads(a[0]); check((m['family'],m['language'],m['word'],m['pos'])==(family,lang,word,y['pos']),'head mismatch')
        # Never pass another family's, spelling's or sense's owner veto. No new reading when a competing old head exists.
        check(db.execute('select count(*) from stage642_model_frequency_handoff where family=? and language=? and word=?',(family,lang,word)).fetchone()[0]==1,'competing active head')
        check(not db.execute("select 1 from effective_decision where family=? and language=? and word=?",(family,lang,word)).fetchone(),'existing base decision requires review')
        prior_decisions=db.execute("select status from stage642_current_decision_status where json_extract(payload,'$.family')=? and json_extract(payload,'$.language')=? and json_extract(payload,'$.word')=?",(family,lang,word)).fetchall()
        check(prior_decisions and all(s=='admitted_experimental' for s, in prior_decisions),'conflicting decision')
        check(not db.execute("select 1 from archival_diagnostic where family=? and language=? and word=? and split='development'",(family,lang,word)).fetchone(),'existing archived scope requires crosswalk')
        n,r,art=src[tuple(loc[:-1])]; article=art['article']; s=article['senses'][slot]
        check((article['lang_code'],article['word'],article['pos'])==(lang,word,y['pos']),'article identity')
        check(digest(s)==y['sense_sha256'] and '; '.join(s['glosses'])==y['gloss'],'sense identity')
        check(article.get('etymology_texts') and not s.get('form_of') and not s.get('alt_of'),'lexical reading evidence missing')
        check(len(m['source_loci'])==1 and m['source_loci'][0][-1]!=slot,'not a distinct source slot')
        # Exact response hash matches the original frozen article except the explicitly reviewed desanimado edition update.
        old=m['source_loci'][0]
        if word!='desanimado': check(old[3]==r['sha256'],'article-level crosswalk drift')
        else:
            check(article['etymology_texts']==['De desanimar y el sufijo -ado.'] and old[-1]==0 and slot==1 and m['gloss']=='falto de ánimo o motivación','desanimado crosswalk drift')
        for i in m['evidence_ids']: check(db.execute('select 1 from stage642_membership_evidence where id=?',(i,)).fetchone(),'missing previous head evidence')
        proof={'previous_membership':headid,'previous_source_locus':old,'previous_evidence_ids':m['evidence_ids'],'source_locus':loc,'capture_row':n,'source_url':r['url'],'sense_sha256':digest(s),'glosses':s['glosses'],'tags':s.get('tags',[]),'etymology_texts':article['etymology_texts'],'editorial_reason':REVIEW[key],'source_role':'pinned_supplement_not_replacement','source_capture_uncompressed_sha256':receipt['source_capture_sha256'],'prior_ledger_sha256':receipt['files']['stage642-intake-followup-ledger.jsonl.gz']['sha256']}
        e={'id':'s642:cross-edition-evidence:'+digest(proof),'record':proof,'family':family,'language':lang,'word':word,'kind':'exact_head_distinct_source_reading'}
        # Keep the existing lexical head and lemma. The new ID is source-reading scoped, not a global canonical ID.
        sid='s642:sense:'+digest([m['lexical_head_id'],'exact_source_locus',loc]); mid='s642:membership:'+digest([family,m['lexeme_id'],sid])
        d={'evidence_ids':sorted(set([e['id']]+m['evidence_ids'])),'status':'admitted_experimental','reason':REVIEW[key],'family':family,'language':lang,'word':word,'membership_id':mid,'previous_head_membership':headid,'source_locus':loc}; d['id']='s642:decision:'+digest(d)
        new={**m,'id':mid,'sense_id':sid,'gloss':y['gloss'],'source_loci':[loc],'decision_id':d['id'],'evidence_ids':d['evidence_ids'],'archive_group':None,'source_reading_tags':s.get('tags',[]),'head_binding':'existing_documented_head','canonical_id':None}
        check(not db.execute('select 1 from stage642_experimental_membership where id=? or (family=? and lexeme_id=? and sense_id=?)',(mid,family,m['lexeme_id'],sid)).fetchone(),'duplicate scope')
        decisions.append(d); evidence.append(e); members.append(new); review_rows.append({'query':query,'language':lang,'word':word,'previous_reading':y,'status':'admitted_experimental','membership_id':mid,'head_ref':m['lexical_head_id'],'reason':REVIEW[key]})
    check(seen==set(REVIEW),'missing editorial cases')
    return members,decisions,evidence,review_rows

def apply(base,out,packet,capture,dry_run=False):
    base=pathlib.Path(base).resolve();out=pathlib.Path(out).resolve();check(sha(base)==BASE,'frozen base mismatch')
    with sqlite3.connect(base.as_uri()+'?mode=ro',uri=True) as db:
        M,D,E,R=plan(db,packet,capture)
    if dry_run:return {'dry_run':True,'new_memberships':len(M),'existing_heads':len({m['lexical_head_id'] for m in M}),'input_sha256':BASE}
    check(not out.exists() and out!=base,'output must be new')
    fd,tmp=tempfile.mkstemp(prefix=out.name+'.',dir=out.parent);os.close(fd)
    try:
        shutil.copyfile(base,tmp)
        with sqlite3.connect(tmp) as db:
            db.execute('pragma foreign_keys=on'); prior={i:p for i,p in db.execute('select id,payload from stage642_model_frequency_handoff')}; original=db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()
            db.execute('begin immediate')
            db.execute('create table stage642_cross_edition_review (query text, language text, word text, slot integer, payload text not null, primary key(query,language,word,slot))')
            db.executemany('insert into stage642_membership_evidence values (?,?)',[(x['id'],canonical(x)) for x in E]);db.executemany('insert into stage642_membership_decision values (?,?,?)',[(x['id'],x['status'],canonical(x)) for x in D]);db.executemany('insert into stage642_experimental_membership values (?,?,?,?,?,?,?,?,?)',[(x['id'],x['family'],x['language'],x['word'],x['lexeme_id'],x['sense_id'],x['lexical_head_id'],x['decision_id'],canonical(x)) for x in M]);db.executemany('insert into stage642_cross_edition_review values (?,?,?,?,?)',[(x['query'],x['language'],x['word'],x['previous_reading']['source_locus'][-1],canonical(x)) for x in R])
            # Keep immutable original intake dispositions; expose the new current view for consumers.
            db.execute('drop view stage642_current_intake_disposition')
            db.execute('''create view stage642_current_intake_disposition as select d.query,d.language,d.word,case when exists(select 1 from stage642_cross_edition_review r where (r.query,r.language,r.word)=(d.query,d.language,d.word)) then json_set(d.payload,'$.cross_edition_resolution',json((select json_group_array(json(r.payload)) from (select payload from stage642_cross_edition_review r where (r.query,r.language,r.word)=(d.query,d.language,d.word) order by slot) r))) else d.payload end as payload from stage642_intake_followup_disposition d''')
            now={i:p for i,p in db.execute('select id,payload from stage642_model_frequency_handoff')};check(len(now)==len(prior)+len(M) and all(now.get(i)==p for i,p in prior.items()),'prior membership loss')
            check(db.execute('select count(*),sum(working_membership) from effective_decision').fetchone()==original,'base view drift');check(db.execute('select count(*) from stage642_current_intake_disposition').fetchone()[0]==1322,'intake loss');check(db.execute('pragma foreign_key_check').fetchall()==[],'FK failure');check(db.execute('pragma quick_check').fetchall()==[('ok',)],'integrity failure');db.commit()
        check(sha(base)==BASE,'base changed');os.replace(tmp,out)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
    result={'input_sha256':BASE,'output_sha256':sha(out),'previous_active_memberships':len(prior),'active_memberships':len(now),'net_new_active_memberships':len(M),'existing_heads':len({m['lexical_head_id'] for m in M}),'previous_active_payloads_preserved':len(prior),'original_effective_unchanged':True,'protected_labels_accessed':False,'production_changed':False,'model_frequency_assigned':False,'quick_check':'ok','foreign_key_check':'ok'}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True,type=pathlib.Path);p.add_argument('--out',required=True,type=pathlib.Path);p.add_argument('--capture',required=True,type=pathlib.Path);p.add_argument('--packet',default=P,type=pathlib.Path);p.add_argument('--dry-run',action='store_true');p.add_argument('--handoff',type=pathlib.Path);a=p.parse_args();r=apply(a.base,a.out,a.packet,a.capture,a.dry_run)
    if not a.dry_run and a.handoff:
        a.handoff.mkdir(parents=True,exist_ok=True);export(a.out,a.handoff);(a.handoff/'stage642-cross-edition-receipt.json').write_text(json.dumps(r,sort_keys=True,indent=2)+'\n')
    print(json.dumps(r,indent=2,sort_keys=True))
