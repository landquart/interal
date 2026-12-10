"""Extend native exact-pool proofs to the fully enumerable high-F DE frontier."""
from pathlib import Path
import re,sys
from importlib.util import spec_from_file_location,module_from_spec
here=Path(__file__).resolve().parent
old=here.parent/'d191-de-recorded-native'
sys.path.insert(0,str(old))
import compile as c
other=spec_from_file_location('d191_apply',old/'apply.py')
a=module_from_spec(other);other.loader.exec_module(a)
a.PARENT='9d2899845b1d01861ec4095c7a99c704fcfaec29c365fd7120d2ede3138653fc'
a.PARENT_TABLES={c.POOL,*c.RANKS,'stage643_en_primary_stade_evidence_d192'}
a.LEDGER='stage643_exact_de_recorded_native_batch_d193'
specs={
 'dic:de:latin-pivot:dicto':{'diktatfrieden':'di[kc]tatfried'},
 'form:de:latin-pivot:formula':{'formeleinheit':'formeleinheit','lewisformel':'lewisformel'},
 'scrib:de:german-pivot:schrift':{
  'blockschrift':'blo[ck]+schrif+t','brotschrift':'brotschrif+t','himmelsschrift':'himmels+chrif+t',
  'keilinschrift':'keilinschrif+t','knotenschrift':'knotenschrif+t','majuskelschrift':'ma[jiy]us[kc]elschrif+t',
  'minuskelschrift':'minus[kc]elschrif+t','runenschrift':'runenschrif+t','schriftgelehrter':'schrif+tgelehr',
  'schrägschrift':'schr(?:a|ae)gschrif+t','silbenschrift':'silbenschrif+t','sperrschrift':'sperrschrif+t',
  'verschriftung':'verschrif+tung','wortschrift':'wortschrif+t','inschriftlich':'inschrif+tlich',
  'schriftsprachlich':'schrif+tsprachlich'},
 'sec:de:latin-pivot:sector':{
  'informationssektor':'informations+e[kc]tor','kreissektor':'kreiss+e[kc]tor',
  'primärsektor':'prim(?:a|ae)rse[kc]tor','quartärsektor':'(?:qu|k)art(?:a|ae)rse[kc]tor',
  'sektorwandel':'se[kc]torwandel','sekundärsektor':'se[kc]und(?:a|ae)rse[kc]tor',
  'tertiärsektor':'terti(?:a|ae)rse[kc]tor'},
 'spec:de:latin-pivot:spectrum':{
  'infrarotspektrum':'(?:infrarot|ultrarot)spe[kc]tr','kernresonanzspektroskopie':'kernresonan[cz]spe[kc]tros[kc]op',
  'linienspektrum':'linienspe[kc]tr'},
 'st:de:latin-pivot:stabilis':{
  'bistabil':'bistabil','geldstabilität':'geldstabilit','lichtstabilität':'lichtstabilit',
  'metastabil':'metastabil','temperaturstabilität':'temperaturstabilit'},
 'struct:de:latin-pivot:structura':{
  'bandstruktur':'bandstru[kc]tur','fiberglasstruktur':'fib(?:er|re)glas+stru[kc]tur',
  'hyperfeinstruktur':'hyperfeinstru[kc]tur','portfoliostruktur':'portfoliostru[kc]tur',
  'ringstruktur':'ringstru[kc]tur','rutilstruktur':'rutilstru[kc]tur',
  'strukturchemie':'stru[kc]turchem','strukturprotein':'stru[kc]turprote'},
}
c.SPECS=specs
c.FLAT={k:v for m in specs.values() for k,v in m.items()}
# A cheap union prefilter: inspect non-overlapping chunks of the same stable
# base tokens first, then individual regular expressions on matches only.
c.PAT=re.compile('|'.join(f'(?:{e})' for e in c.FLAT.values()))
if __name__=='__main__':
 op=sys.argv[1]
 if op=='compile':
  db,web,sub,wheel,approved,out=map(Path,sys.argv[2:])
  with c.ro(db) as d:y=c.compile(d,c.scan(web,sub,wheel,approved))
  out.write_text(c.J(y)+'\n')
  print([(x['model'],x['F'][0],x['effective_max']) for x in y['models'] if x['rank_table']==c.RANKS[0]])
  print(y['waiting'])
 elif op=='apply':a.run(*map(Path,sys.argv[2:]))
 else:raise SystemExit('compile or apply only')
