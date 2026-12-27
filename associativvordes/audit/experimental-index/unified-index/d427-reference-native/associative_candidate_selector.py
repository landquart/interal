"""Interal candidate selection (not A/Pe). Every fact refers to one base, one target meaning and one country.
Statuses describe evidence, not guesses. Inputs may also be independently audited source decisions, whose references are retained.
"""
from math import sqrt,isfinite
from dataclasses import dataclass,field
LANGS=('en','de','fr','es','it','ru')
TH={'n':3.0,'v':0.5}
def wilson(k,n):
 if not (isinstance(k,int) and isinstance(n,int) and n>0 and 0<=k<=n):raise ValueError('bad sample')
 z=1.96;p=k/n;a=1+z*z/n;m=(p+z*z/(2*n))/a;d=z*sqrt(p*(1-p)/n+z*z/(4*n*n))/a;return max(0,m-d),min(1,m+d)
def frequency(pos,mode,ref,ipm=None,k=None,n=None,lower=None,upper=None,loss_ipm=0):
 if pos not in TH:raise ValueError('POS must be n or v')
 if mode=='missing' or not ref:return 'unknown'
 t=TH[pos]
 if mode in ('lemma_ceiling','monosemous','sample'):
  if ipm is None:return 'unknown'
  if not isfinite(ipm) or ipm<0:raise ValueError('bad IPM')
  if mode=='lemma_ceiling':return 'fail' if ipm<t else 'unknown'
  if mode=='monosemous':lo=hi=ipm
  else:
   if not isfinite(loss_ipm) or loss_ipm<0:raise ValueError('bad possible loss')
   q1,q2=wilson(k,n);lo=max(0,ipm*q1-loss_ipm);hi=ipm*q2
   # Observed subframe may give a true lower but never a whole-corpus upper.
   if upper is None:return 'pass' if lo>=t else 'unknown'
   if not ipm<=upper:raise ValueError('sample cannot exceed whole-lemma ceiling')
   hi=min(hi,upper) if ipm==upper else upper
 elif mode=='scope_bounds':
  if lower is not None and (not isfinite(lower) or lower<0):raise ValueError('bad lower')
  if upper is not None and (not isfinite(upper) or upper<0):raise ValueError('bad upper')
  if lower is not None and upper is not None and lower>upper:raise ValueError('reversed interval')
  lo,hi=lower,upper
 else:raise ValueError('unknown measurement mode')
 return 'pass' if lo is not None and lo>=t else 'fail' if hi is not None and hi<t else 'unknown'
def matches_scope(record, target=None, lang=None, pos=None):
 return all(expected is None or field not in record or record[field] == expected
            for field, expected in (('target', target), ('lang', lang), ('pos', pos)))

def option(pos,o,*,target=None,lang=None):
 # Historical grammatical adaptation is permitted; validated lexical affixes relative to base are not.
 if not o.get('ref') or not matches_scope(o,target,lang,pos):return 'unknown'
 member=o.get('primary_member')
 if member and target is not None and (member.get('scope')!=target or not matches_scope(member,target,lang,pos)):return 'unknown'
 tests=[o.get(f) for f in ('same_root_form','no_extra_lexical_affix','exact_primary_meaning','right_pos')]
 if any(v is False for v in tests):return 'fail'
 measurement=o.get('frequency',{'mode':'missing','ref':None})
 if not matches_scope(measurement,target,lang,pos):return 'unknown'
 f=frequency(pos,**{k:v for k,v in measurement.items() if k not in ('target','lang','pos')})
 if f=='fail':return 'fail'
 return 'pass' if all(v is True for v in tests) and f=='pass' else 'unknown'
def operand(pos,rec,*,target=None,lang=None):
 if not matches_scope(rec,target,lang,pos):return 'unknown'
 options=rec.get('options',[]);verdict=[option(pos,o,target=target,lang=lang) for o in options]
 if 'pass' in verdict:return 'pass'
 # An explicit dictionary/complete source finding is required to exhaust ALL viable national alternatives.
 if rec.get('alternatives_exhausted_ref') and 'unknown' not in verdict:return 'fail'
 return 'unknown'
def primary(c,*,target=None,lang=None):
 parts=c.get('required_pos');proof=c.get('pos_applicability_ref')
 if not proof or parts is None or not matches_scope(c,target,lang):return 'unknown',{}
 if not parts or not set(parts)<=set(TH):raise ValueError('explicit N/V applicability required for roots')
 ev={p:operand(p,c.get('operands',{}).get(p,{}),target=target,lang=lang) for p in sorted(set(parts))}
 return ('nonfull' if 'fail' in ev.values() else 'full' if set(ev.values())=={'pass'} else 'unknown'),ev
def valid_derivative(d,*,target=None,lang=None):
 # No requirement that derivative DENOTE what the root denotes. The relationship, not an identical meaning, must be documented.
 return bool(matches_scope(d,target,lang) and d.get('id') and all(d.get(s) for s in ('national_lexeme_ref','etymology_ref','preserved_base_ref','relation_of_meanings_ref')))
def confirmed_earlier_type(case):
 # Explicit source evidence on this scope only; no lexical blacklist for a field, ending, POS or substring.
 supplied=list(case.get('earlier_type_evidence',[]))
 if case.get('earlier_type'):supplied.append(case['earlier_type'])
 order=(5,3,4,1)
 for typ in order:
  if typ==3 and case.get('whole_word_panel'):
   from whole_word_type3 import assess
   if assess(case['whole_word_panel'],case['target'],LANGS)['confirmed']:return typ
  for record in supplied:
   if record.get('type')!=typ or not record.get('exact_scope_ref'):continue
   if 'target' in record and record['target']!=case.get('target'):continue
   if typ==5 and not record.get('functional_grammatical_ref'):continue
   if typ==4 and not ((record.get('community_use_ref') and record.get('usual_direct_borrowing_ref')) or record.get('methodology_explicit_example_ref')):continue
   return typ
 return None
def select(case):
 target=case.get('target')
 has_target=isinstance(target,str) and bool(target.strip())
 blocked=confirmed_earlier_type(case) if has_target else None
 if blocked:
  return {'status':'earlier_type_'+str(blocked),'countries':{},'actions':[]}
 if case.get('non_root_kind') and case.get('non_root_ref'):return {'status':'not_a_root_object','countries':{},'actions':[]}
 if not has_target:raise ValueError('exact target is required')
 boundary=case.get('boundary',{})
 if boundary.get('state')=='proved_affixed' and boundary.get('attested_segmentation') and boundary.get('inventory_ref'):
  return {'status':'not_an_independent_root','countries':{},'actions':[]}
 if boundary.get('state')!='pass' or not boundary.get('proof'):
  return {'status':'verify_root_and_earlier_types','countries':{},'actions':['check_root_boundary_and_earlier_types']}
 if set(case.get('countries',{}))!=set(LANGS):raise ValueError('exactly six control languages')
 states={};actions=[]
 for l in LANGS:
  rec=case['countries'][l]
  if not matches_scope(rec,target,l):rec={}
  p,ops=primary(rec,target=target,lang=l)
  # Previously fully adjudicated national certificate, allowed only with a source locator/scope and an explicit fixed outcome;
  # never infer it from reference membership, rank absence, or an English lexical pointer.
  cert=rec.get('validated_national_certificate')
  if cert and cert.get('ref') and cert.get('target')==target and matches_scope(cert,target,l) and cert.get('state') in ('full','nonfull'):
   if p!='unknown' and p!=cert['state']:raise ValueError('conflicting national certificates')
   p=cert['state']
  if p=='full':state='full';actions.append((l,'skip_derivatives'))
  elif p=='unknown':state='primary_unknown';actions.append((l,'verify_applicable_primary_N_V'))
  elif any(valid_derivative(d,target=target,lang=l) for d in rec.get('derivatives',[])):state='nonfull_with_derivative'
  elif rec.get('exhaustive_no_derivative_ref'):state='nonfull_no_support'
  else:state='nonfull_needs_derivative';actions.append((l,'verify_national_derivatives'))
  states[l]={'state':state,'operands':ops}
 vals=[v['state'] for v in states.values()];F=vals.count('full');D=vals.count('nonfull_with_derivative');U=vals.count('primary_unknown');R=vals.count('nonfull_needs_derivative')
 # Mutually exclusive minima: ordinary >=3 proved nonfull with support, hybrid >=4 full and >=1 such nonfull.
 if D>=3:status='ordinary'
 elif F>=4 and D>=1:status='hybrid'
 else:
  ordinary_possible=D+R+U>=3
  extra_full=max(0,4-F);hybrid_possible=extra_full<=U and D+R+U-extra_full>=1
  status='insufficient_evidence' if ordinary_possible or hybrid_possible else 'not_associative_on_current_complete_evidence'
 return dict(status=status,full=F,nonfull_with_derivative=D,unknown_primary=U,nonfull_requiring_derivative=R,countries=states,actions=actions)
