"""Reproduce the exact Russian formation-only cohort; no corpus or membership writes."""
from collections import Counter
import gzip, hashlib, json, os, sqlite3, sys
from pathlib import Path
from integrate_stage643_development_ledger import cap_from_base

ROOT=Path(__file__).resolve().parent
BASE=ROOT.parent/'interal641/snapshot/base.sqlite'
RU=ROOT.parent/'interal641/kaikki/ru.gz'
REPLAY=Path(os.environ.get('INTERAL_STAGE643_REPLAY','/tmp/interal-eight-replay'))
HEAD='22f6ca9f42f0aa767d9aa996abe39d841bfc007f'
BASE_HASH='dd9165474dab9b739e35a5e2c6b218dfe456c26ad7457bd24e9b884a03b858a1'
RU_HASH='86a781a5685d614efd439e326eed0bf0ad9cda9f67b854f8b6c93212c5345b3e'
def qurl(lemma): return 'https://en.wiktionary.org/wiki/'+lemma+'#Russian'
L='https://cld.bbaw.de/lemma/lat/'
T='https://www.cnrtl.fr/etymologie/'
# component, model suffix, established donor, independent historical editorial source, decision
R={
 '725':('-tor','latin-pivot:auditor','723',['https://gramota.ru/meta/audit'], 'Unambiguously audit-relational adjective in the locked slot, directly derived from аудитор + -ский. Existing audited Latin audītor branch settles the first step; -ский is downstream.'),
 '7695':('-ulus','latin-pivot:modulus','7687',['https://www.cnrtl.fr/etymologie/mod%C3%A8le'], 'Russian dictionary explicitly derives the verb from модель; locked verb reading concerns construction of a model, not the unrelated mould reading. French modèle and Italian modello preserve Latin modulus; Russian -ировать is downstream.'),
 '5434':('φωνή:lexical_compound','greek-pivot:homophonos',None,[T+'homophone'], 'Exact Russian linguistic noun, not an adjective; its documentary article explicitly gives Greek ὁμόφωνος with ὁμός and φωνή. The unrelated homographs and alternative POS are not included. ATILF independently records the same Greek formative path for the parallel linguistic noun.'),
 '9226':('ob-','prefix:against:ob','9174',[T+'opposition',L+'oppono'], 'French opposition is the explicit donor of the matched noun; the established French path passes through Latin oppositio and ob-ponere, with assimilated ob-. The source supports the shared model across meanings of this borrowed lexeme, without allocating any sense frequency.'),
 '10810':('-iste','french-pivot:soliste','10788',['https://www.cnrtl.fr/definition/soliste',T+'solo'], 'Exact musical performer sense borrowed from French soliste, which TLFi derives from solo + -iste. This suffix model is distinct from the native Russian verb of performing solo.'),
 '10811':('-ировать','native-suffix:solo-performance:-irovat',None,[T+'solo'], 'Exact verb of solo performance, explicitly from Russian соло + -ировать and not from солист. Locked Russian donor slots independently point to Italian solo, which TLFi traces to Latin solus.'),
 '3392':('pro-','prefix:forward:pro',None,[L+'procurator','https://thrax.mpiwg-berlin.mpg.de/mpiwg-mpdl-cms-web/lt/GetDictionaryEntries?dictionary=ls&inputType=lemma&language=lat&outputFormat=html&outputType=dictFull&query=procuro'], 'Matched noun explicitly borrowed from Latin procurator, cited by Lewis & Short as an agent noun on procuro. The independently documented pro- + curo precedes the agentive ending.'),
 '3582':('-iste:professional_suffix','french-pivot:dentiste',None,[T+'dentiste'], 'Exact dentist noun explicitly borrowed from French dentiste, analyzed by TLFi as dent + -iste. The first lexical derivative is the French professional formation, not Russian orthographic endings.'),
 '8019':('-tura','latin-pivot:natura','8006',['https://www.dictionnaire-academie.fr/article/A9N0130',T+'nature'], 'Only the scientist sense, not the artistic sense. Russian source gives French naturaliste; Académie derives that head from Latin naturalis, which continues the independently documented natura pivot.'),
 '10584':('-ela','latin-pivot:sequela',None,['https://gramota.ru/biblioteka/spravochniki/slovar-spravochnik-neprostye-slova/sikvel','https://www.ahdictionary.com/word/search.html?q=sequel'], 'Gramota independently identifies the same continuation noun borrowed from English sequel. AHD documents that exact literary/cinematic reading and the chain through French sequelle to Latin sequēla from sequī. The lexical action/result noun is the formative pivot, not the later adaptation.'),
 '5857':('con-','prefix:together:con',None,[T+'collaboration',T+'collaborer'], 'Modern noun from French collaboration. The medieval direct-noun path and documented modern French verb-derived path both converge on Late Latin col-laborare, the first assimilated con- plus labor branch. No archived gloss is broadened or reassigned.'),
 '4270':('-ire','latin-pivot:finire',None,[T+'finir','https://www.ahdictionary.com/word/search.html?q=finish'], 'Russian race-ending noun comes from English finish; English noun rests on the verb from Old French finir. TLFi establishes finir from Latin finire derived from finis. Verbalization in Latin predates subsequent English noun conversion.') ,

}
def dg(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def rows(p):
    with gzip.open(p,'rt') as f: return list(map(json.loads,f))
def ident(i): return 'et11:membership:'+i
def hs(b): return hashlib.sha256(b).hexdigest()
def prose(a):
    s=a.get('etymology_text',a.get('etymology_texts',[]))
    return ' '.join(s) if isinstance(s,list) else s
def main():
    if dg(BASE)!=BASE_HASH or dg(RU)!=RU_HASH: raise ValueError('Pinned source drift')
    gfile=REPLAY/'archived-group-blockers.jsonl.gz'
    gg=rows(gfile)
    baseline=json.loads((REPLAY/'receipt.json').read_text())
    groups_hash=hs(gzip.decompress(gfile.read_bytes()))
    if groups_hash!=baseline['archived-group-blockers_sha256']: raise ValueError('Replay/receipt drift')
    pending={i:g for g in gg if g['language']=='ru' for i in g['scopes_awaiting_current_formative_proof']}
    tf=ROOT/'stage643-earliest-formation-blocker-source-triage.jsonl.gz'
    triage_hash=hs(gzip.decompress(tf.read_bytes()))
    ledger=json.loads((ROOT/'stage643-incremental-integrated-development-ledger-20261203.json').read_text())
    if triage_hash!=ledger['source_digests']['triage']: raise ValueError('Triage drift')
    triage={q['scope']:(g,q) for g in rows(tf) if g['language']=='ru' and not g['contains_uninspected_non_development_scope'] for q in g['pending_development_readings']}
    reviewed={x['scope']:x for x in rows(ROOT/'integrated-reviewed-bindings.jsonl.gz')}
    excluded={(x['language'],x['word'].casefold()) for f in ROOT.glob('owner-exact-model-decisions-20261203-*exclusions.jsonl.gz') for x in rows(f)}
    manual=json.loads((ROOT/'membership-manual-decisions-20261203.json').read_text())
    excluded.update((q['language'],s.casefold()) for q in manual if q.get('verdict') in {'exclude','excluded','reject'} for s in q['words'])
    requests={}
    for i in R:
        s=ident(i); g,t=triage[s]
        if s not in pending or (s in reviewed and reviewed[s]['documented_model']) or (g['language'],t['word'].casefold()) in excluded: raise ValueError('Scope not new and admitted: '+s)
        slots=t['exact_literal_slots']
        if len(slots)!=1 or slots[0][0]!=RU_HASH: raise ValueError('Ambiguous/non-pinned native reading')
        requests[slots[0][1]]=i
    snapshots={}
    with gzip.open(RU,'rb') as f:
        for n,b in enumerate(f,1):
            if n in requests or n==352130:
                snapshots[n]=(hs(b),json.loads(b))
    result=[]; touched=Counter()
    with sqlite3.connect(BASE.as_uri()+'?mode=ro&immutable=1',uri=True) as db:
        for i in sorted(R,key=int):
            scope=ident(i); group,t=triage[scope]
            pin,n,h,slot=t['exact_literal_slots'][0]; rowhash,a=snapshots[n]; sense=a['senses'][slot]
            ident_row=db.execute('SELECT family,language,word,lexeme_id,sense_id,role,model_id,split,status,payload FROM archival_diagnostic WHERE id=?',(scope,)).fetchone()
            family,lang,word,lexeme,sense_id,role,old_model,split,status,payload=ident_row
            source=json.loads(payload)
            if (family,lang,old_model)!=(group['family'],'ru',group['archival_group']) or (family,lang,old_model)!=(pending[scope]['family'],'ru',pending[scope]['old_model']):raise ValueError('Unbound scope')
            if a['lang_code']!='ru' or a['word']!=t['word'] or a['word']!=word or a['pos']!=t['archival_POS'] or h!=rowhash or source['gloss'] not in sense['glosses'] or sense.get('alt_of') or sense.get('form_of') or not prose(a):raise ValueError('Locked exact reading drift')
            if (split,status,source['source_status'])!=('development','derivative_working_only','confirmed') or role=='base':raise ValueError('Scope outside development')
            component,suffix,donor,urls,reason=R[i]
            if donor:
                d=reviewed[ident(donor)]
                if d['family']!=family or d['documented_first_component']!=component or d['authority'] not in {'exact_confirmed_archive_scope','prior_owner_working_scope','owner_accepted'}:raise ValueError('Unbound donor')
            derived_key='stage643:model:'+family.split(':')[-1]+':ru:'+suffix
            f=json.loads(db.execute('SELECT payload FROM spelling_frequency WHERE language=? AND word=? AND mode=?',(lang,word,'exact')).fetchone()[0])
            r=dict(scope=scope,family=family,language=lang,word=word,lexeme=lexeme,sense=sense_id,role=role,old_model=old_model,base_status=status,source_status='confirmed',authority='exact_confirmed_archive_scope',POS=a['pos'],gloss=source['gloss'],development_only=True,documented_model=derived_key,documented_first_component=component,frequency_F=None,spelling_upper_F=cap_from_base(f),membership_changed=False,frequency_transferred=False,donor_scope=ident(donor) if donor else None,decision_reason=reason,historical_sources=[dict(url=u) for u in urls],source_capture=dict(archive='ru.gz',entry='ru.gz',archive_sha256=pin,edition='ru',line=n,original_line=n,record_sha256=h,raw_sha256=h,slot=slot,POS=a['pos'],glosses=sense['glosses'],etymology=prose(a),dictionary_url=qurl(word)))
            if i=='10811':
                sh,sa=snapshots[352130]
                if (sa['word'],sa['pos'])!=('соло','noun') or 'Italian solo' not in prose(sa): raise ValueError('Russian lexical donor locator drift')
                r['historical_sources'].append(dict(archive='ru.gz',archive_sha256=RU_HASH,word='соло',pos='noun',original_line=352130,raw_sha256=sh,glosses=[s['glosses'] for s in sa['senses']],etymology=prose(sa)))
            result.append(r); touched[old_model]+=1
    complete=sum(len(g['scopes_awaiting_current_formative_proof'])==touched[g['old_model']] for g in gg if g['old_model'] in touched)
    rec=dict(schema='stage643-eight-stream-russian/1',parent_sha=HEAD,base_sha256=BASE_HASH,source_locks={'ru.gz':RU_HASH},archival_blocker_input_sha256=groups_hash,triage_input_sha256=triage_hash,records=result,new_model_documentations=len(result),archival_pools_losing_first_formation_blocker_tentative=complete,frequency_changed=False,automatic_membership_changes=False,production_changed=False,global_inventory_certified=False)
    output=json.dumps(rec,ensure_ascii=False,indent=2,sort_keys=True)+'\n'
    if '--write' in sys.argv: (ROOT/'eight-stream-5-cohort.json').write_text(output)
    else: print(output,end='')
if __name__=='__main__':main()
