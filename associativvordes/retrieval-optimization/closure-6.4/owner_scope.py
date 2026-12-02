#!/usr/bin/env python3
"""Append-only owner adjudication. Source records, archival roles, and new decisions stay distinct.
Does not alter reference, frozen retrieval, existing catalogue, or production.
"""
import collections as C, gzip, hashlib, json, pathlib as P, sqlite3, sys, zipfile

def require(c,msg):
    if not c: raise ValueError(msg)
def sha(p):
    with open(p,'rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def canon(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
def digest(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def stable(prefix,*keys):return prefix+':'+digest(keys)
def write(p,x):p.write_text(json.dumps(x,ensure_ascii=False,sort_keys=True,indent=2)+'\n',encoding='utf-8')
PIN={'reference':'8bac5bd17fe1ad3e8d7fd7fc6c0b63c99605c871ca771651a1280d2b2f00e5b1','catalog':'328e40fe01297e9b4341af3edf465f5848352aea990884edd384b6dfbee6ccef'}
# id, prior family, destination (None = exclude), language, lemma, correspondence, exact source slot
ROWS=[
(5740,'jur','just','de','Justiz','just',('de',4524,0)),
(5772,'jur','just','es','justicia','just',('ru',99052,0)),
(2701,'civ','civ','es','ciudadano','ciu',('ru',99081,0)),
(2690,'civ','cit','fr','citoyen','cit',('ru',73261,0)),
(None,'dent','dent','en','dandelion','dan',('de',243256,0)),
(10119,'rup','rup','ru','банкротство','рот',('ru',268734,0)),
(3212,'cresc',None,'de','Croissant','croiss',('de',153072,0)),
(6008,'liber','liber','en','deliver','liver',('ru',691242,1)),
(1734,'alter','alter','de','altruistisch','altru',('de',5812,0)),
(3416,'da','don','de','Donator','don',('de',1062476,0)),
(3424,'da','don','fr','donation','don',('ru',39440,0))]
BASES={796:('mov','it','muovere',('ru',1152574,0)),972:('aper','es','abrir',('de',9638,0)),8545:('pac','en','peace',('ru',4149,0))}
# These are distinct owner-authorized family allocations, not quantitative normative acceptance.
NEW={'just':{'historical_anchor':'la:iustus','linked_family':'jur','meaning_hint':'справедливый'},'cit':{'historical_anchor':'fr:cité','linked_family':'civ','meaning_hint':None},'don':{'historical_anchor':'la:donare','linked_family':'da','meaning_hint':'дарить'}}
EXTERNAL={
'Justiz':[('https://logeion.org/iustitia','iustitia is derived from iustus (Georges and Lewis dictionaries).')],
'justicia':[('https://logeion.org/iustitia','iustitia is derived from iustus.')],
'citoyen':[('https://www.cnrtl.fr/etymologie/citoyen','TLFi traces citoyen to cité, with -ain later merged with -ien.'),('https://www.cnrtl.fr/etymologie/cit%C3%A9','TLFi attests ciutat, ciptet, cité and the Latin origin civitas.')],
'банкротство':[('https://www.treccani.it/vocabolario/bancarotta/','Treccani derives bancarotta from banca rotta.'),('https://www.treccani.it/vocabolario/rotto/','Treccani identifies rotto as a participle of rompere and Latin ruptus, participle of rumpere.')],
'Croissant':[('https://www.cnrtl.fr/etymologie/croissant/nom','TLFi identifies croissant as a substantivized present participle of croître.'),('https://www.cnrtl.fr/etymologie/cro%C3%AEtre','TLFi derives croître from Latin crescere.')],
'altruistisch':[('https://www.cnrtl.fr/etymologie/altruisme','TLFi explains the formation of altruisme via autrui with the Latin etymon alter.'),('https://www.cnrtl.fr/definition/altruiste?referer=www.cuteslator.com','TLFi derives altruiste from altruisme using -iste.')],
'Donator':[('https://logeion.org/donator','Latin donator, donor.'),('https://cld.bbaw.de/lemma/lat/dono','Lewis and Short documents dōno, related to donum.')],
'donation':[('https://www.cnrtl.fr/etymologie/donation','TLFi derives French donation from Latin donatio.'),('https://alatius.com/ls/index.php?l=donatio','Lewis and Short derives donatio from dono.')],
'muovere':[('https://www.treccani.it/vocabolario/muovere/','Treccani gives Latin movere and the variant movere; no separate derivational event in this transition.')]
}

def check_payload(p):
    require(p['schema']=='stage64-owner-final-overlay/1','schema')
    require(len(p['entries'])==11 and len(p['base_variants'])==3,'owner scope census')
    require(len(p['families'])==3,'new family census')
    keys=set();counts=C.Counter()
    for r in p['entries']:
        require(r['authority']=='owner_explicit','authority')
        require(r['reading']['language']==r['language'] and r['reading']['word']==r['word'] and r['reading']['gloss']==r['gloss'],'exact reading')
        for d in r['decisions']:
            k=(d['family_id'],r['language'],r['lexeme_id'],r['sense_id']);require(k not in keys,'duplicate scope');keys.add(k);counts[d['status']]+=1
            require(d['id']==stable('stage64:owner-decision',*k),'stable scoped ID')
            require(not d['scientific_gold'] and d['canonical_membership_id'] is None,'no gold promotion')
        if r['to_family'] and r['to_family']!=r['from_family']:
            require([d['status'] for d in r['decisions']]==['excluded','eligible'],'atomic transfer')
            require(r['decisions'][1]['model_id'] is None,'do not copy old model on transfer')
    require(counts=={'eligible':10,'excluded':6},'owner outcomes')
    for r in p['base_variants']:
        require(r['archival_role']=='base' and not r['derivative_review_eligible'] and r['model_id'] is None,'base role gate')
        require(r['membership_decision']=='unchanged','no base membership exclusion')
    require(not p['production_changed'] and not p['reference_changed'],'immutability')
    return dict(counts)

def main(root,out):
    out.mkdir(parents=True,exist_ok=True)
    ref=root/'Interal_reference_projection.zip'; cat=root/'review_extract/result/experimental-index.sqlite'; final=root/'review_extract/Interal_6.4_final_retrieval.zip'
    require(sha(ref)==PIN['reference'] and sha(cat)==PIN['catalog'],'input pin')
    finalhash=sha(final)
    records={(x['edition'],x['line']):x for x in map(json.loads,(out/'source-records.jsonl').read_text().splitlines())}
    archive={};roles={};oldfamilies=set();basecounts=C.Counter()
    with zipfile.ZipFile(ref) as z:
        for split in ('development','internal_validation','archive_quarantine'):
            pre='projections/'+split+'/'
            def rows(n):
                b=z.read(pre+n+'.jsonl');require(hashlib.sha256(b).hexdigest()==json.loads(z.read(pre+'SHA256SUMS.json'))[n+'.jsonl'],'reference entry pin');return list(map(json.loads,b.splitlines()))
            lex={x['id']:x for x in rows('lexemes')};senses={x['id']:x for x in rows('senses')};oldfamilies.update(x['id'] for x in rows('families'))
            for m in rows('effective_memberships'):
                x=lex[m['lexeme_id']];s=senses[m['sense_id']];require(s['lexeme_id']==x['id'],'sense scope')
                k=m['id'];require(k not in archive,'duplicate membership');archive[k]=(m,x,s,split)
                role=m.get('role');isbase=role=='base';kind='base_lexical_classification' if isbase else 'derivative_candidate' if role in ('member','representative') else 'role_unresolved'
                roles[k]=dict(id=k,split=split,lexeme_id=x['id'],sense_id=s['id'],family_id=m.get('family_id'),family_label_id=m.get('family_label_id'),language=x['language'],word=x['lemma_candidate'],archival_role=role,review_route=kind,derivative_review_eligible=kind=='derivative_candidate',archival_model_id=m.get('model_id'),model_assignment_validated=False)
                if isbase:require(m.get('model_id') is None,'base with model');basecounts[split]+=1
    require(len(archive)==13240 and basecounts=={'development':395,'internal_validation':97},'role census')
    c=sqlite3.connect(cat.resolve().as_uri()+'?mode=ro&immutable=1',uri=True);c.row_factory=sqlite3.Row
    with zipfile.ZipFile(final) as z:
        with gzip.GzipFile(fileobj=z.open('64_resume/final/evidence-review.jsonl.gz')) as f: reviews={x['id']:x for x in map(json.loads,f)}
        with gzip.GzipFile(fileobj=z.open('64_resume/final/frozen-evaluation-rows.jsonl.gz')) as f: frozen={x['id']:x for x in map(json.loads,f)}
    require(set(frozen)==set(archive),'frozen/archive census')
    def read(loc,l,w,g):
        ed,line,slot=loc;x=records[ed,line];a=x['article'];require(a['lang_code']==l and a['word']==w,'source word and language');gl=a['senses'][slot].get('glosses',[]);require(g in gl and sum(g in s.get('glosses',[]) for s in a['senses'])==1,'unique source sense')
        return {'edition':ed,'line':line,'slot':slot,'language':l,'word':w,'pos':a.get('pos'),'gloss':g,'raw_sha256':x['raw_sha256'],'line_without_eol_sha256':x.get('line_without_eol_sha256'),'etymology_texts':a.get('etymology_texts',[]),'etymology_links':a.get('etymology_links',[])}
    families=[]; fids={}
    for f,info in NEW.items():
        require('et11:family:'+f not in oldfamilies,'already registered: reconcile IDs first')
        fids[f]='stage64:owner-family:'+f
        families.append(dict(id=fids[f],element_id='stage64:owner-element:'+f,form=f,**info,linked_family_id='et11:family:'+info['linked_family'],normative_acceptance='not_assessed',status='owner_authorized_family_scope',not_a_new_gold_family=True))
    entries=[];prior_ids=set();raw_mismatches=[]
    for num,old,new,l,w,form,loc in ROWS:
        fam='et11:family:'+old;prevs=list(c.execute('select * from decision where family=? and language=? and lemma=?',(fam,l,w)))
        require(len(prevs)<=1,'ambiguous existing decision')
        prior=dict(prevs[0]) if prevs else None
        if num is not None:
            m,x,s,split=archive['et11:membership:'+str(num)];require(split=='development' and x['language']==l and x['lemma_candidate']==w and m['family_label_id']==fam,'archive scope');li,si,g=x['id'],s['id'],s['gloss'];archive_id=m['id'];old_model=m.get('model_id')
        else:
            require(prior is not None,'nonarchive source decision');m=x=s=None;split='prior_development_review';archive_id=None;old_model=None;o=json.loads(prior['payload'])['original'];li,si,g=o['lexemeId'],o['senseId'],prior['sense']
        reading=read(loc,l,w,g);aliases=[]
        if prior:
            require(prior['sense']==g,'prior sense mismatch');prior_ids.add(prior['id']);o=json.loads(prior['payload'])['original'];aliases.append({'lexeme_id':o['lexemeId'],'sense_id':o['senseId'],'prior_decision_id':prior['id'],'scope':'same pinned dictionary article and reading; not general lexical identity merge'})
            # The prior raw locator may use the line without newline. Never overwrite an old locator.
            ev=o['correspondence']['evidence'][0];oldloc=json.loads(ev['locator']);require((oldloc['edition'],oldloc['line'],oldloc['senseSlot'])==loc,'prior locator mismatch')
            if oldloc['rawSHA256'] not in (reading['raw_sha256'],reading['line_without_eol_sha256']):raw_mismatches.append({'word':w,'old_sha256':oldloc['rawSHA256'],'new_raw_sha256':reading['raw_sha256'],'locator':list(loc),'resolution':'source-lock, article, gloss and slot verified; preserve both locators, no hash equivalence claimed'})
        def decision(f,status,model):
            k=(f,l,li,si);return dict(id=stable('stage64:owner-decision',*k),family_id=f,status=status,correspondence=form,model_id=model,model_validated=False,canonical_membership_id=None,scientific_gold=False)
        ds=[]
        if new!=old:ds.append(decision(fam,'excluded',None))
        if new:ds.append(decision(fids.get(new,'et11:family:'+new),'eligible',old_model if new==old else None))
        entries.append(dict(word=w,language=l,gloss=g,from_family=fam,to_family=fids.get(new,'et11:family:'+new) if new else None,lexeme_id=li,sense_id=si,archive_membership_id=archive_id,archival_role=m.get('role') if m else None,archival_model_id=old_model,split=split,reading=reading,identity_aliases=aliases,prior_catalog_decision=prior,prior_archive_record=m,prior_documentary_review=reviews.get(archive_id),external_evidence=[dict(url=u,summary=s,accessed='2026-12-02') for u,s in EXTERNAL.get(w,[])],decisions=ds,authority='owner_explicit',model_state='pending_independent_model_verification' if new else 'excluded',normative_thresholds_not_applied=True))
        # Do not present an owner-resolved case again in a review queue.
        if archive_id:roles[archive_id]['review_route']='owner_resolved';roles[archive_id]['derivative_review_eligible']=False
    bases=[]
    for num,(f,l,w,loc) in BASES.items():
        k='et11:membership:'+str(num);m,x,s,split=archive[k];require(m['role']=='base' and m['model_id'] is None and x['language']==l and x['lemma_candidate']==w,'base record mismatch');a=records[loc[:2]]['article'];require(a['word']==w and a['lang_code']==l,'base source mismatch')
        # Preserve archival role. Do not equate different gloss slots with a new sense.
        bases.append(dict(id=k,family_id='et11:family:'+f,language=l,word=w,gloss=s['gloss'],lexeme_id=x['id'],sense_id=s['id'],archival_role='base',model_id=None,derivative_review_eligible=False,membership_decision='unchanged',authority='owner_role_correction',source={'edition':loc[0],'line':loc[1],'raw_sha256':records[loc[:2]]['raw_sha256'],'etymology_texts':a.get('etymology_texts',[])},external_evidence=[dict(url=u,summary=t,accessed='2026-12-02') for u,t in EXTERNAL.get(w,[])]))
    payload=dict(schema='stage64-owner-final-overlay/1',date='2026-12-02',input_pins={**PIN,'retrieval_archive':finalhash},previous_freeze_unchanged=True,reference_changed=False,production_changed=False,entries=entries,base_variants=bases,families=families,prior_locator_hash_mismatches=raw_mismatches,policy='etymological relation plus nondeformation; semantic association separate; variants of base lexical word do not form derivative models',scientific_acceptance=False)
    counts=check_payload(payload);write(out/'owner-decisions.json',payload)
    # All archival roles, including control rows, are used only for routing the post-freeze worklist.
    # Do not reuse the opened internal validation as a new independent test.
    with (out/'role-routing.jsonl').open('w',encoding='utf-8') as f:
        for r in sorted(roles.values(),key=lambda x:x['id']):f.write(canon(r)+'\n')
    db=out/'owner-overlay.sqlite';require(not db.exists(),'fresh output required');d=sqlite3.connect(db);d.execute('pragma foreign_keys=on');d.executescript('''
    create table family(id text primary key, payload text not null);
    create table owner_entry(id text primary key,language text not null,word text not null,lexeme_id text not null,sense_id text not null,payload text not null,unique(language,lexeme_id,sense_id));
    create table decision(id text primary key,entry_id text references owner_entry(id),family_id text not null,status text not null check(status in ('eligible','excluded')),payload text not null,unique(entry_id,family_id));
    create table supersedes(prior_id text primary key,entry_id text references owner_entry(id),payload text not null);
    create table role_routing(id text primary key,route text not null,payload text not null);
    create table meta(key text primary key,value text not null);
    create view eligible as select e.language,e.word,e.lexeme_id,e.sense_id,d.family_id,d.id,d.payload from owner_entry e join decision d on d.entry_id=e.id where d.status='eligible';
    create view exclusions as select e.language,e.word,e.lexeme_id,e.sense_id,d.family_id,d.id,d.payload from owner_entry e join decision d on d.entry_id=e.id where d.status='excluded';
    ''')
    with d:
        for f in families:d.execute('insert into family values (?,?)',(f['id'],canon(f)))
        for r in entries:
            k=stable('stage64:owner-entry',r['language'],r['lexeme_id'],r['sense_id']);d.execute('insert into owner_entry values (?,?,?,?,?,?)',(k,r['language'],r['word'],r['lexeme_id'],r['sense_id'],canon(r)))
            for dec in r['decisions']:d.execute('insert into decision values (?,?,?,?,?)',(dec['id'],k,dec['family_id'],dec['status'],canon(dec)))
            if r['prior_catalog_decision']:d.execute('insert into supersedes values (?,?,?)',(r['prior_catalog_decision']['id'],k,canon(r['prior_catalog_decision'])))
        d.executemany('insert into role_routing values (?,?,?)',((r['id'],r['review_route'],canon(r)) for r in sorted(roles.values(),key=lambda x:x['id'])))
        d.executemany('insert into meta values (?,?)',[(k,canon(v)) for k,v in sorted(payload['input_pins'].items())])
    require(d.execute('pragma integrity_check').fetchall()==[('ok',)] and not d.execute('pragma foreign_key_check').fetchall(),'sqlite integrity');require(dict(d.execute('select status,count(*) from decision group by status'))==counts,'decision census');require(d.execute('select count(*) from supersedes').fetchone()[0]==len(prior_ids)==3,'prior scope replay');d.close()
    old_remaining=[r for r in reviews.values() if not r['retrieved_frozen'] and r['review_status']=='unresolved'];require(len(old_remaining)==806,'previous unresolved census');resolved_arch={r['archive_membership_id'] for r in entries if r['archive_membership_id']};remaining=[r for r in old_remaining if r['id'] not in resolved_arch];remaining_der=[r for r in remaining if roles[r['id']]['derivative_review_eligible']];remaining_base=[r for r in remaining if roles[r['id']]['review_route']=='base_lexical_classification'];remaining_role=[r for r in remaining if roles[r['id']]['review_route']=='role_unresolved'];require(len(remaining)==len(remaining_der)+len(remaining_base)+len(remaining_role),'queue partition')
    with (out/'remaining-derivative-candidates.jsonl').open('w',encoding='utf-8') as f:
        for r in remaining_der:f.write(canon(r)+'\n')
    report=dict(schema='stage64-owner-overlay-receipt/1',counts=counts,owner_words=11,owner_tasks_remaining=0,new_family_scopes=3,base_role_census=dict(basecounts),role_routes=dict(C.Counter(r['review_route'] for r in roles.values())),prior_decisions_superseded=len(prior_ids),old_catalog_decisions_preserved=c.execute('select count(*) from decision').fetchone()[0],old_unresolved=806,resolved_old_unresolved=806-len(remaining),remaining_unresolved=len(remaining),remaining_derivative_candidates=len(remaining_der),remaining_base_classification=len(remaining_base),remaining_role_unresolved=len(remaining_role),input_pins=payload['input_pins'],owner_payload_sha256=sha(out/'owner-decisions.json'),db_sha256=sha(db),roles_sha256=sha(out/'role-routing.jsonl'),remaining_derivative_queue_sha256=sha(out/'remaining-derivative-candidates.jsonl'),raw_locator_hash_mismatches=len(raw_mismatches),integrity=True,reference_changed=False,production_changed=False,independent_test_available=False,stage64_complete=False)
    require(sha(ref)==PIN['reference'] and sha(cat)==PIN['catalog'] and sha(final)==finalhash,'immutable sources after run');write(out/'receipt.json',report);c.close();print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main(P.Path(sys.argv[1]),P.Path(sys.argv[2]))
