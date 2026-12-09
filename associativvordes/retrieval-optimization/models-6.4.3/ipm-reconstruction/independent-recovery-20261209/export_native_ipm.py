"""Export only source-published or count-verified IPM; never assign to canonical senses."""
import collections, csv, hashlib, json, sys
from decimal import Decimal, localcontext
from pathlib import Path
root=Path(sys.argv[1]); rec=json.loads((root/'receipt.json').read_text()); counts=collections.Counter(); skipped=collections.Counter()
sha=lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
with (root/'source-native-ipm.tsv').open('w',encoding='utf8',newline='') as f:
 w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['source','word','native_pos','line','publisher_ipm','count','denominator','status'])
 for s,meta in sorted(rec['sources'].items()):
  p=root/(s.replace('/','__')+'.json');assert sha(p)==meta['sha256'];r=json.loads(p.read_text());n=r['totals'].get('publisher_denominator')
  for word,rows in sorted(r['heads'].items()):
   for loc,pos,value,kind,extra in rows:
    if kind=='publisher_ipm':
     assert Decimal(value).is_finite() and Decimal(value)>=0;w.writerow([s,word,pos or '',loc,value,(extra or {}).get('count',''),'','publisher_native_aggregate']);counts[s]+=1
    elif '/lifcach_' in s:
     assert n and n==r['totals']['count_mass'];v=Decimal(extra['published_ipm'].replace(',',''));assert v.is_finite() and v>=0
     with localcontext() as ctx:
      ctx.prec=50; exact=Decimal(value)*1000000/n; half=Decimal(5).scaleb(v.as_tuple().exponent-1)
      if abs(exact-v)>half:skipped[s]+=1;continue
     w.writerow([s,word,pos or '',loc,str(v),value,n,'count_and_publisher_agree']);counts[s]+=1
summary={'native_ipm_rows':sum(counts.values()),'rows_by_source':dict(counts),'unverified_publisher_rounding_rows':dict(skipped),'sha256':sha(root/'source-native-ipm.tsv'),'lexical_or_sense_ipm_assigned':0}
(root/'native-ipm-receipt.json').write_text(json.dumps(summary,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps(summary,indent=2))
