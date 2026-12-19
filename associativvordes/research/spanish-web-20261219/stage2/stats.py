from common import *
import csv
s=json.load(open('summary.json'))
zones={r[0]:int(r[1]) for r in list(csv.reader(open('zones.tsv'),delimiter='\t'))[1:]}
latam='ar bo cl co cr cu do ec sv gt hn mx ni pa py pe pr uy ve'.split()
es=zones['es'];la=sum(zones.get(t,0) for t in latam)
n=s['words']['keep'];assert n==sum(zones.values())
for t,a,b in [('es',38802841,es),('LatAm',42658987,la),('other',183139620,n-es-la)]:
 print(t,a,b,round(100*b/n,4),round(100*(1-b/a),4))
