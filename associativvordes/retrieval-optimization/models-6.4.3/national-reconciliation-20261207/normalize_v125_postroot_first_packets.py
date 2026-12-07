#!/usr/bin/env python3
"""Verify frozen source witnesses and normalize exact scoped corrections, never infer from spelling."""
import argparse,collections,hashlib,json,re,sqlite3,zipfile,zlib
from pathlib import Path
from reconcile_national_formation import canon,digest,require
PA='d659553ae6234a78d4e954cddd46d401b4c09dacf078af93f102db991097e9f9'
PR='6b5e931c9f7a3348b6ad693f256173cabbdc37218c3c13de1415804ee26eb746'
PD={'less':'aa494932757da82d56214c4acfe6e0d7d2afe0160efa5504c68a74d31bbe0fac','cond':'cad79f789ea1fcd415a2f981eb5d29ac119a3c45327788aaf5a0ad7531305778'}
LAT='933ba8fde0ef06823f69a130c95ba6f345ece3cb1603514b17972d1edd421d32'
ET='1d6a5c2e73fcf956889428cb0e6e2d5dd1dba59837b3b5a2d172e70d098f5c72'
SHA={'en':'bc3e7c565e210795ccb7c95da894dc71bf4de352c5e263f178f233157ef8aec5','de':'1b86924f4102ae3d1a4092f727b66464d4d0cf0eb6be8335530bbcbb18516217'}
D={
 'interaktiv':'prefix:between:inter:postroot:quality:iv','Interaktivität':'prefix:between:inter:postroot:quality:iv',
 'Interaktion':'prefix:between:inter:postroot:action:tion','Projektion':'latin-pivot:proiectio',
 'Komponente':'latin-pivot:componens','Komposition':'latin-pivot:compositio','Kompositionsübung':'latin-pivot:compositio',
 'Komponist':'german-pivot:komponist',
 'Direktion':'latin-pivot:directio','Direktor':'latin-pivot:director','Direktorenvilla':'latin-pivot:director',
 'Konstruktion':'latin-pivot:constructio','konstruktiv':'latin-pivot:constructivus','Konstruktivität':'latin-pivot:constructivus'}
def sha(a):return hashlib.sha256(a if isinstance(a,bytes) else a.encode()).hexdigest()
def load(p,pin):
 require(digest(p)==pin,'review boundary changed: '+p.name)
 return [(json.loads(x),sha(x.rstrip(b'\r\n')))for x in p.read_bytes().splitlines()]
def once(sql,*a):
 x=sql.execute(*a).fetchall(); require(len(x)==1,'source position not unique');return x[0]
def run(n,latin,ar,out):
 require(digest(latin)==LAT and digest(ar)==ET,'reviewed source edition drift')
 et={}
 with zipfile.ZipFile(ar)as z:
  for t in ('memberships','senses','lexemes','decisions'):
   et[t]={}
   for b in z.open(f'database/{t}.jsonl'):
    o=json.loads(b);et[t][o['id']]=(o,sha(b.rstrip(b'\r\n')),sha(b))
 assert all(o[0]['status']=='working_included'for m,o in et['memberships'].items() if m in ('et11:membership:9222','et11:membership:9223'))
 cache={}
 for k,h in SHA.items():
  p=n/f'v107-original-cache/{k}-original-lexical-cache.sqlite'
  require(digest(p)==h,'physical article cache drift: '+k)
  cache[k]=sqlite3.connect(p.resolve().as_uri()+'?mode=ro&immutable=1',uri=True)
 def get(k,w,i):
  h,bb=once(cache[k],'select sha256,body_z from raw where line=? and word=?',(i,w));b=zlib.decompress(bb)
  require(sha(b)==h,'raw bytes changed');return json.loads(b),h
 acc=collections.defaultdict(list);holds=collections.Counter()
 aa=load(n/'en-v124-prefix-suffix-audit/v124-en-prefix-suffix-exact.jsonl',PA)
 need={e['physical_line']:e for r,_ in aa for e in r['latin']}
 with latin.open('rb') as f:
  for i,b in enumerate(f,1):
   if i not in need:continue
   e=need.pop(i);x=b.split(b'</entryFree>',1)[0]+b'</entryFree>';require(sha(x)==e['sha256'] and e['edition_sha256']==LAT and ('id="'+e['id']+'"').encode()in x,'Latin printed locus moved')
 require(not need,'printed Latin source coordinates missing')
 for r,h in aa:
  if not r['result'].startswith('confirmed_split_model'):holds[(r['lane'],'en')]+=1;continue
  ar0=[et[k][i]for k,i in (('memberships',r['scope']),('senses',r['sense']),('lexemes',r['lexeme']))]
  require([x[1]for x in ar0]==r['archive_rows_sha256'] and ar0[0][0]['status']=='working_included' and ar0[1][0]['gloss']==r['gloss'],'archived EN scope mismatch')
  o,hh=get('en',r['word'],r['source_original']['line']);slots={s['id']:s for s in o['senses']if 'id'in s}
  require(hh==r['source_original']['sha256']and o['pos']==r['pos'] and bool(r['source_original']['slot_ids']) and
    all(r['gloss']in slots[i]['glosses']and not slots[i].get('form_of') and not slots[i].get('alt_of') for i in r['source_original']['slot_ids']),
    'not an exact English recipient reading')
  require(r['proposed_model'] and not r['target_exists'] and r['do_not_migrate_bare_typed_external_automatically'],'target collision or excessive transfer')
  acc[r['lane']].append(dict(scope=r['scope'],lexeme=r['lexeme'],sense=r['sense'],word=r['word'],language='en',old_model=r['old_model'],new_model=r['proposed_model'],
      expected_F=r['F'],proof_sha256=h,branch=r['proposed_model'].rsplit(':',1)[-1],source_class='exact_latin_printed_donor_and_approved_recipient'))
 rr=load(n/'ru-pon-formation-correction/v123-ru-first-confirmed-model-splits.jsonl',PR)
 for r,h in rr:
  if r['status']=='source_confirmed_split_exact_user':continue  # already applied V124; no replay/recount
  q=r['prior']; require(r['status'].startswith('source_confirmed_split') and r['no_new_admission_or_frequency_calculation'] and len(r['proposed_exact_scopes'])>=2,'invalid reviewed RU disposition')
  for u in r['proposed_exact_scopes']:
   if u['membership'].startswith('s642:'):
    t=u['live_source_fields']['source']['published_binding']; v=u['live_source_fields']['source']['intake_identity']
    require((t['id'],t['lexeme_id'],t['sense_id'],t['word'],t['source_reading'],t['parent_membership_id'])==
       (u['membership'],u['lexeme'],u['sense'],u['word'],'женск. к оппонент','et11:membership:9232') and
       v['decision_id']==t['decision_id'] and not v['production'] and 'opponens'in t['source_formation'][0], 'serial Russian 6.4.2 source scope')
   else:
    a=et['memberships'][u['membership']][0];s=et['senses'][u['sense']][0];l=et['lexemes'][u['lexeme']][0]
    require((a['status'],a['sense_id'],a['lexeme_id'],s['gloss'],l['lemma_candidate'])==('working_included',u['sense'],u['lexeme'],u['gloss'],u['word']),'archived RU scope mismatch')
    require(bool(u['archived_formal_chain']or u['source_receipts']) and bool(r['latin_and_recipient_sources']),'unverified Russian derivation')
   acc[q['lane']].append(dict(scope=u['membership'],lexeme=u['lexeme'],sense=u['sense'],word=u['word'],language='ru',old_model=q['model'],new_model=u['suggested_model'],
       expected_F=u['f'],expected_typed_frequency=bool(u['typed_frequency']),expected_membership_sha256=u['membership_hash'],proof_sha256=h,
       branch=u['distinct_postroot']+' / '+u['pivot'],source_class='reviewed_exact_russian_archival_donor'))
 dd=n/'de-v124-prefix-suffix-audit'
 ss=load(dd/'source-pins.jsonl','55e5fe8c2da257b84a11e93e140b036fe2cf61476532999ca8ecd17d97934cc5')
 for s,_ in ss:require(digest(dd/s['file'])==s['sha256'],'German printed source drift')
 for lane,pin in PD.items():
  for r,h in load(dd/f'{lane}-exact-priority-packet.jsonl',pin):
   require(r['lane']==lane,'German lane differs')
   tag,branch,_=r['proposal']
   if not tag.startswith('confirmed'):holds[(lane,'de')]+=tag not in ('retain',);continue
   require(r['word']in D and len(r['scopes'])==(2 if r['word']=='Konstruktivität' else 1) and bool(r['exact_raw']),'unreviewed or unpinned German decision')
   for x in r['scopes']:
    u=x['database'][0]; sp=u['membership']
    if x['scope'].startswith('s642:'):
     v=sp['source']['intake_identity'];t=sp['source']['published_binding']
     require(tag=='confirmed_later_extension' and (v['id'],v['word'],v['sense_id'])==(x['scope'],r['word'],x['sense']) and t['id']==x['scope'] and not v['production'] and not t['production'],
        'DE secondary branch lacks approved exact intake')
     require(v['decision_id']==t.get('decision_id') or (r['word']=='Direktorenvilla' and t['parent_membership_id']=='et11:membership:9965' and t['source_line']==1199715 and t['source_sense_slot']==0),
        'missing exact independent DE derivative source')
     s=dict(lexeme_id=v['lexeme_id'])
    else:
     s=x['archives']['senses'][1]
     for tag0,k in (('memberships','memberships'),('senses','senses'),('lexeme_archive','lexemes'),('decisions','decisions')):
      z0=x['archives'][tag0];require(et[k][z0[1]['id']][0]==z0[1] and z0[0] in et[k][z0[1]['id']][1:],'archived DE row differs from source')
     require(x['archives']['memberships'][1]['status']=='working_included' and sp['gloss']==s['gloss'],'exact current German scope mismatch')
    for p in r['exact_raw']: require(get('de',p['word'],p['line'])[1]==p['sha'],'original German dictionary line mismatch '+r['word'])
    use=r['model'].split(':prefix:')[0]+':'+D[r['word']]
    acc[lane].append(dict(scope=x['scope'],lexeme=s['lexeme_id'],sense=x['sense'],word=r['word'],language='de',old_model=r['model'],new_model=use,
       expected_F=r['frequency']['F'],expected_membership_sha256=u['membership_sha256'],proof_sha256=h,branch=branch+' / '+D[r['word']],
       source_class='reviewed_original_german_recipient_and_root_adjacent_donor'))
 for lane,y in acc.items():
  require(len(y)==len({r['scope']for r in y}),'one scope scheduled twice')
  require(all(r['old_model'].split(':')[:4]==r['new_model'].split(':')[:4] and r['old_model']!=r['new_model'] for r in y),'lane model escapes family or language')
  y.sort(key=lambda r:(r['language'],r['old_model'],r['new_model'],r['scope']))
 require(set(acc)=={'less','cond'},'exact separate lanes missing')
 out.write_text(canon(dict(schema='stage643-owner-postroot-batch-v1',lanes=acc))+'\n')
 print(canon(dict(verified_per_lane={l:dict(collections.Counter(r['language']for r in y))for l,y in sorted(acc.items())},
     still_held=[[list(k),v]for k,v in sorted(holds.items())],sha256=digest(out))))
if __name__=='__main__':
 p=argparse.ArgumentParser()
 for k in ('national','latin','archive','out'):p.add_argument('--'+k,type=Path,required=True)
 a=p.parse_args();run(a.national,a.latin,a.archive,a.out)
