"""python r38_cldf_verify.py r38-resource-evidence.json. Downloads only official pinned CSVs needed for the cited facts; discards the raw in memory."""
import hashlib,sys,csv,io,urllib.request,json
r=json.load(open(sys.argv[1]))
for name,source in r['cldf'].items():
 wanted=r['cldf_rows'][name];ids={x['id'] for x in wanted};base=f"https://raw.githubusercontent.com/{source['repo']}/{source['rev']}/cldf/"
 def rows(fn):
  buf=urllib.request.urlopen(urllib.request.Request(base+fn,headers={'User-Agent':'Interal linguistic research source verifier'}),timeout=90).read()
  assert hashlib.sha256(buf).hexdigest()==source['files'][fn];return list(csv.DictReader(io.StringIO(buf.decode('utf-8-sig'))))
 pars={x['ID']:x['Name'].lower().removeprefix('the ').removeprefix('to ') for x in rows('parameters.csv')};langs={x['ID']:x['Name'] for x in rows('languages.csv')};forms={x['ID']:x for x in rows('forms.csv') if x['ID'] in ids};cogs={}
 if name=='iecor':cogs={x['Form_ID']:x['Cognateset_ID'] for x in rows('cognates.csv') if x['Form_ID'] in ids}
 for expected in wanted:
  x=forms[expected['id']];assert expected['form']==x['Form'] and expected['concept']==pars[x['Parameter_ID']] and expected['language']==langs[x['Language_ID']] and expected['cognate_set']==cogs.get(x['ID'])
  if name=='wold':assert expected['loan_rating']==x['Borrowed']
 print(name,'checked',len(wanted),source['rev'])
