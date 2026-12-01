#!/usr/bin/env python3
"""Scenario extrapolation for the finite source-proposal workload only."""
import argparse, json, math, sqlite3
from pathlib import Path

def run(root,frame,out):
 def get(n):return json.loads((root/n).read_text())
 n1=get('compact-one-warm/report.json');n5=get('compact-five-4/report.json');n25=get('compact-twentyfive/report.json')
 s1=get('support-one/report.json');s5=get('support-five-serial/report.json');p5=get('support-five/report.json')
 f1=get('freq-one/report.json');f5=get('freq-five/report.json');con=get('final-index/report.json');audit=get('final-index/provenance.json')
 def affine(a,b,x1,x5,x):
  slope=(b-a)/(x5-x1);fixed=a-slope*x1;return max(0,fixed)+max(0,slope)*x
 # The same serial source-support method at both scales. Parallel ratio is a scenario, not a guarantee.
 serial_ratio=p5['seconds']/s5['seconds'];scenarios={};sizes={}
 with sqlite3.connect(f'file:{frame}?mode=ro',uri=True) as db:
  counts=[n for n, in db.execute('select count(*) from element group by edition,stratum')];N=db.execute('select count(*) from historical_anchor').fetchone()[0]
  for pct in [1,5,25,100]:sizes[str(pct)]={'historical':(N*pct+99)//100,'typed':sum((n*pct+99)//100 for n in counts)}
 for x in sizes.values():x['total']=x['historical']+x['typed']
 for pct in (25,100):
  x=sizes[str(pct)]['total'];x1=sizes['1']['total'];x5=sizes['5']['total'];ratio=x/x5
  native=n25['seconds'] if pct==25 else affine(n5['seconds'],n25['seconds'],n5['counts']['completed'],n25['counts']['completed'],sizes[str(pct)]['historical'])
  native_lo=native if pct==25 else native*.75;native_hi=native if pct==25 else native*2
  support=affine(s1['seconds'],s5['seconds'],x1,x5,x)
  freq=affine(f1['wallSeconds'],f5['wallSeconds'],x1,x5,x)
  consolidation_lo=con['seconds'];consolidation_hi=con['seconds']*ratio
  audit_time=audit['wallSeconds']*ratio
  # Sensitivity bounds are chosen engineering scenarios, not confidence or guaranteed worst-case bounds.
  warm=[native_lo+support*serial_ratio+freq+consolidation_lo+audit_time,native_hi+support+freq+consolidation_hi+audit_time]
  size=con['databaseBytes']*ratio
  scenarios[str(pct)]={'units':x,'nativeWarmSeconds':[native_lo,native_hi],'nativeMeasured':pct==25,'sourceSupportSerialPointSeconds':support,'sourceSupportParallelScenarioSeconds':support*serial_ratio,'frequencyThreeWorkerPointSeconds':freq,'consolidationSecondsScenario':[consolidation_lo,consolidation_hi],'portableAuditProportionalSeconds':audit_time,'warmTotalSecondsScenario':warm,'coldAddSecondsObserved':n5['cacheBuildSeconds']+35.49367596299999,'outputDBBytesLinearPoint':round(size),'outputDBBytesSensitivity':[round(size*.6),round(size*1.5)],'workspaceBytesAtLinearPointScenario':[round(size*3),round(size*5)]}
 result={'schema':'stage62-scaling-scenarios/1','denominator':233933,'nestedCounts':sizes,'measuredNative25':n25,'observedSerialSupportParallelRatioAt5':serial_ratio,'observedSourceSupport1Seconds':s1['seconds'],'observedSourceSupport5SerialSeconds':s5['seconds'],'observedFrequency1Seconds':f1['wallSeconds'],'observedFrequency5Seconds':f5['wallSeconds'],'scenarios':scenarios,'assumptions':['Frozen finite source frame and unchanged sources. No normative or independent linguistic claims.','Affine source-support and frequency curves fit the measured 1 and 5 percent runs, same worker counts; native 100 extrapolated from 5 and 25 percent four-worker runs.','Consolidation lower scenario uses unchanged measured 5% time and upper scenario scales proportional to units. Both are sensitivities, not statistical bounds.','Output database linear projection uses measured 5% bytes; 0.6x to 1.5x sensitivity is an explicitly chosen scenario for reuse and heavy-tail variability, not measured confidence. Workspace 3x–5x output excludes original archives.','No reliable peak memory forecast for 100%; frequency maps, graph result queues, joins and page cache may be nonlinear. Use bounded batches, monitor memory and run 25% verification before full expansion.','The 25% pilot only processed the EtymDB graph; all other 25% and all 100% values are projections. Live model inference and semantic adjudication cost are excluded.'],'scientificAcceptance':False}
 out.write_text(json.dumps(result,ensure_ascii=False,indent=2,sort_keys=True)+'\n');print(json.dumps(result['scenarios'],indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();[p.add_argument(x,type=Path) for x in ('root','frame','out')];a=p.parse_args();run(a.root,a.frame,a.out)
