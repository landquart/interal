"""One disputed position, p.41 of the methodology. No A/Pe, population weights, extra IPM cutoff, spelling votes or assumed roots. Fraction arithmetic after the approved distance table is supplied."""
from fractions import Fraction as F
import collections,json
def choose(variants,lemmas,groups,distances,attested_group_support=None,common_source=None):
 if len(set(variants))!=len(variants) or len(variants)<2:raise ValueError('distinct compared sounds required')
 seen=set();totals=collections.defaultdict(lambda:collections.defaultdict(F));means={};observed_groups=collections.defaultdict(set)
 for x in lemmas:
  l,k=x['l'],x['lemma'];ident=(l,k)
  if l not in groups or ident in seen:raise ValueError('unknown language or duplicate lemma')
  seen.add(ident);obs=[F(str(n)) for n in x['IPM'].values() if n is not None]
  if any(n<0 for n in obs):raise ValueError('negative frequency')
  if not obs:continue
  mean=sum(obs,F())/len(obs);means[ident]=mean
  if not mean:continue
  forms=x['pronunciations'];assert forms and x.get('source') and len({j['id'] for j in forms})==len(forms)
  for form in forms:
   sound=form['segment'];d={z:F(str(distances[sound][z])) for z in variants if distances[sound][z] is not None}
   if not d:raise ValueError('incomparable segment; do not guess alignment')
   winner=[z for z in d if d[z]==min(d.values())]
   for z in winner:
    totals[l][z]+=mean/(len(forms)*len(winner));observed_groups[z].add(groups[l])
 shares={l:{z:by[z]/sum(by.values(),F()) for z in variants} for l,by in totals.items() if sum(by.values(),F())}
 if not shares:raise ValueError('no language supplied a positive measured total')
 scores={z:sum((by[z] for by in shares.values()),F()) for z in variants};best=[z for z in variants if scores[z]==max(scores.values())];stage='sum_of_equal_language_shares'
 if len(best)>1:
  # Source p.41 mentions support in groups. Require an audited group input for a REAL tie; do not silently turn absent IPMs into unexamined group support.
  if attested_group_support is None:raise ValueError('frequency tie: supply attested group evidence for the tied sounds')
  gs={z:set(attested_group_support[z]) for z in best};best=[z for z in best if len(gs[z])==max(map(len,gs.values()))];stage='greatest_group_count'
 if len(best)>1:
  if not common_source or not common_source.get('documented_scope_ref') or common_source.get('segment') not in best:raise ValueError('historical tie: require the actual matching sound in the closest common source')
  best=[common_source['segment']];stage='source_only_after_two_equalities'
 return dict(winner=best[0],stage=stage,score={k:str(v) for k,v in scores.items()},language_shares={l:{k:str(v) for k,v in s.items()} for l,s in shares.items()},lemma_means={l+':'+w:str(v) for (l,w),v in means.items()},active_languages=len(shares))
