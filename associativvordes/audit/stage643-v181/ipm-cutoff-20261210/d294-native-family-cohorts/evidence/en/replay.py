"""One exact rooted-branch join for EN AG and LOC, with explicit semantic branches."""
import hashlib,json,sqlite3,sys
from pathlib import Path
src=Path(sys.argv[1])
d=Path(__file__).parent
doc=json.loads((d/'native.json').read_bytes())
NS='4d03b6cba283744756c57ff661c2c6cbfe34fcf8ff513a966576cf7d97e91a99'
assert doc['source_sha256']==NS
N={int(k):a for k,a in doc['articles'].items()}
c=sqlite3.connect(src.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
c.execute('pragma query_only=ON')
def H(s):return hashlib.sha256(s.encode()).hexdigest()
def get(t,w,args):
    s,=c.execute('SELECT payload FROM '+t+' WHERE '+w,args).fetchone()
    return json.loads(s),H(s)
def E(i,expected):
    a=N[i]
    assert expected in a['etymology'], (i,expected)
    return dict(word=a['word'],pos=a['pos'],line=i,sha256=a['source_sha256'],etymology=a['etymology'])
def G(i,*slots):
    a=N[i]
    return [dict(source=[NS,i,k,a['source_sha256'],a['senses'][k].get('id')],glosses=a['senses'][k]['glosses']) for k in slots]
AG='stage643:model:ag:en:latin-pivot:activus'
LOC='stage643:model:loc:en:latin-pivot:loco'
active=E(19063,'Latin āctīv(us)')
activate=E(6147,'From active + -ate.')
activity=E(6148,'from Latin activitas')
activation=E(22946,'From active + -ation, or from activate + -ion.')
locate=E(10383,'from locus')
location=E(18674,'from locare')
translocation=E(10405,'From trans- + location.')
T='stage643_v181_reconciled_census'; V='stage643_v293_effective_scope_formation'
out=[]
def attach(line,k,model,anchor_id,direct,evidence,reading,why,links=()):
    A=N[line]
    E(line,direct)
    ref=A['word']+'\t'+A['pos']; fam='et11:family:'+model.split(':')[2]
    cid,=c.execute(f"SELECT id FROM {T} WHERE json_extract(payload,'$.language')='en' AND json_extract(payload,'$.family')=? AND json_extract(payload,'$.reference')=?", (fam,ref)).fetchone()
    j,jh=get(T,'id=?',(cid,));s=j['slots'][k]
    g,=G(line,k)
    assert s['source']==g['source'] and s['glosses']==g['glosses'] and s['status']=='undecided' and not s['holds'] and not s.get('model')
    assert c.execute(f'SELECT development_overlay,exact_whole_slot_model FROM {V} WHERE census_id=? AND source_slot=?',(cid,k)).fetchone()==(None,None)
    a='et11:membership:'+str(anchor_id)
    am,ah=get('membership','id=?',(a,)); mm,mh=get('model','id=?',(model,))
    assert c.execute('SELECT model_id FROM binding WHERE membership_id=?',(a,)).fetchone()==(model,)
    assert am['documented_model']==model and mm['family']==fam and am['family']==fam and mm['language']=='en'
    # Anchor only the earlier formation, never use its semantics or frequency for this target.
    assert am['documented_first_component']==('-iv' if model==AG else '-ō:denominal_verb')
    existing=c.execute('SELECT m.id FROM membership m JOIN lexical_identity l ON l.id=m.lexeme_id WHERE m.family=? AND m.language=? AND l.word=?',(fam,'en',A['word'])).fetchall()
    assert not existing,(ref,existing)
    locators=list(links)+['https://kaikki.org/dictionary/English/meaning/'+A['word'][0]+'/'+A['word'][:2]+'/'+A['word']+'.html']
    out.append(dict(census_id=cid,census_sha256=jh,source=s['source'],view_slot=k,raw_glosses=s['glosses'],family=fam,language='en',reference=ref,proposed_model=model,disposition='exact_formation_documented_admission_separate',
        proof=dict(donor_chain=evidence,independent_semantic_reading=reading,why=why,publisher_locators=locators,native_formation=A['etymology'],archive_only_for_membership=True),
        locks=[[T,'id=?',[cid],jh],['membership','id=?',[a],ah],['model','id=?',[model],mh]],membership_admitted=False,frequency_changed=False,rank_changed=False,whole_head_formation_claimed=False,other_slots_unchanged=True,development_only=True))
metalabel='Exact specialist reading. Documented immediate formation carries the already formed active/activ- constituent. No enabling operational facts, frequency/policy inference, or reclassification of the scientific term.'
for line,base,bid,pfx,par,parslot in [
 (308648,'activate',1540,'auto',308649,0),
 (308649,'activation',1544,'auto',22946,2),
 (512523,'activate',1540,'co',293962,0),
 (911126,'activate',1540,'hetero',911127,0),
 (507762,'activate',1540,'hyper',290149,0),
 (696111,'activity',1545,'hypo',332238,0),
 (1000937,'activity',1545,'myo',1000938,0),
 (313473,'active',1539,'neuro',19063,0),
 (397003,'activity',1545,'photo',134772,0),
 (1040131,'activity',1545,'piezo',1040130,0),
 (696416,'activation',1544,'radio',22946,1),
 (763238,'activate',1540,'super',575582,0),
 (379750,'activate',1540,'trans',6147,3),
 (702029,'activity',1545,'vaso',338560,0),
]:
    a=N[line]; donor={'active':active,'activate':activate,'activation':activation,'activity':activity}[base]
    route=[donor,active] if donor!=active else [active]
    if par in (332238,1000938,134772,1040130,338560):route.append(E(par,f'From {pfx}- + active.'))
    elif par not in (19063,22946,6147):route.append(E(par,f'From {pfx}- + activation.'))
    attach(line,0,AG,bid,f'From {pfx}- + {base}.',route,G(par,parslot),metalabel)
attach(162723,0,AG,1539,'From bio- + active.',[E(162722,'From bio- + active.'),active],G(162722,0),
 'A biologically active material, noun use of the already formed adjective, independently attested in the plural. Not the terrarium adjective.', ['https://pmc.ncbi.nlm.nih.gov/articles/PMC13294610/'])
attach(273616,0,LOC,6127,'From co- + location.',[location,locate,E(71912,'From co- + locate.')],G(71912,0),
 'Instance of locating together, not a transfer onto the older lookalike collocate. Either explicit nominal path or co-locate carries preformed locare.',
 ['https://our-languages.canada.ca/en/writing-tips-plus/collocate-co-locate','https://www.dictionary.com/browse/co-location'])
attach(11862,0,LOC,6127,'from echo- + location.',[location,locate],G(18674,0),
 'Griffin explicitly explains echo-location as location by means of echoes. The source asserts meaningful use and coining, not a route based on sound alone.',
 ['https://pubmed.ncbi.nlm.nih.gov/17776129/','https://www.nature.com/articles/158046a0'])
attach(555671,0,LOC,6126,'From geo- + locate.',[locate],G(10383,0),
 'Specific modern use involving geo coordinates. Target-native production explicitly uses preformed locate, not a fresh bare loc formation.',
 ['https://www.dictionary.com/browse/geolocate','https://dictionary.cambridge.org/dictionary/english/geolocation'])
tr_links=['https://1828.mshaffer.com/d/word/translocation','https://logeion.uchicago.edu/translocare','https://truthbook.com/urantia-book-viewer-core/1924-Websters-Dictionary-Edition/LETTER-T.pdf#page=85']
for k,semantic in enumerate((0,0,2,1,0,2,1)):
    attach(58468,k,LOC,6126,'+ locate, a back-formation from translocation.',[locate,location,translocation],G(10405,semantic),
      'Both documentary analyses (locate, or back-formation from translocation) retain locare before trans-. The older independently attested translocare also uses established locare. Pin the exact comparative reading, not automatic transfer of a different sense or frequency.',tr_links)
attach(58469,0,LOC,6126,'The noun is derived from the verb; see -ate.',[E(58468,'+ locate, a back-formation from translocation.'),locate,location,translocation],G(58468,5),
      'The one frozen noun scope is a substance moved, a documented verb-derived nominal reading. Do not copy the noun/translocation frequency or infer another sense.',tr_links)
assert len(out)==26,len(out)
holds={
 'localise':dict(article=E(242385,'From local + -ise.'),same_carrier=E(10381,'From local + -ize.'),guard='orthographic variant explicitly referred to localize, not a new independent candidate; leave archived target unchanged in this development-only batch'),
 'adlocation':dict(article=E(1161766,'+ location'),guard='exact grammatical term yet to be verified independently; do not copy the allocation donor merely because of ad-'),
 'autoactivity':dict(article=E(935043,'From auto- + activity.'),comparison=E(383789,'From auto- + reactivity.'),guard='sole frozen gloss is a synonym pointer; enough for lead, not independent exact sense/provider match'),
 'coactive':dict(article=E(262802,'See Latin coactum.'),comparison=E(262803,'From co- + active.'),guard='separate Latin coactum compulsion reading; cannot inherit ACTIVUS by homograph, not rejected by this receipt'),
 'fanac':dict(article=E(527868,'Shortened fan + activity.'),guard='retention of exact -iv formative remains unproven')
}
print(json.dumps(dict(records=out,counts={'ag':15,'loc':11},held=holds),sort_keys=True,ensure_ascii=False,indent=2))
