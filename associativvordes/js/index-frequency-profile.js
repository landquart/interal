import { BASE_CATEGORY_WEIGHTS, CATEGORY_ORDER, LANGUAGE_SOURCES } from './config-frequency-sources.js';
import { normalizeLanguageSource } from './language-source-descriptor.js';
import { ipmToScore, meanNonZero, isIncompleteFrequencySource } from './frequency-loader.js';

import { aggregateIpmFromBreakdown } from './ipm-aggregate.js';

export const INDEX_FREQUENCY_PROFILE_VERSION='table-roster-1';
// Table observations are not whole-lexeme, POS or sense certification.
export function compileIndexFrequencyProfile(language, fullyReadSourceIds=[]) {
  const full=new Set(fullyReadSourceIds), roster=LANGUAGE_SOURCES[language]||{};
  const categories=CATEGORY_ORDER.filter(c=>roster[c]?.length);
  const total=categories.reduce((s,c)=>s+BASE_CATEGORY_WEIGHTS[c],0);
  const descriptors=categories.map(category=>({
    category,weight:BASE_CATEGORY_WEIGHTS[category]/total,
    sources:roster[category].map(source=>{
      const {sourceId,fileName}=normalizeLanguageSource(category,source);
      const cutoff=typeof source==='object'&&source.cutoffIpm!=null?Number(source.cutoffIpm):NaN;
      return {sourceId,read:full.has(sourceId),incomplete:isIncompleteFrequencySource(source,fileName),
        cutoff:Number.isFinite(cutoff)&&cutoff>=0?cutoff:null};
    })
  }));
  return observations=>{
    const category_breakdown={};
    let frequency_score=categories.length?0:null,min=0,max=0;
    for(const {category,weight,sources} of descriptors){
      const ipm_values=[],ipm_intervals=[],source_ids=[];
      for(const s of sources){
        source_ids.push(s.sourceId);
        const value=Object.hasOwn(observations,s.sourceId)?observations[s.sourceId]:null;
        if(value!=null&&(typeof value!=='number'||!Number.isFinite(value)||value<0))throw Error('Invalid observed IPM: '+s.sourceId);
        const ipm=value??(s.read&&!s.incomplete?0:null);
        ipm_values.push(ipm);
        ipm_intervals.push(ipm==null?{min:0,max:s.read?s.cutoff:null}:{min:ipm,max:ipm});
      }
      const n=sources.length,category_ipm=meanNonZero(ipm_values),category_score=ipmToScore(category_ipm);
      const category_interval={min:ipmToScore(ipm_intervals.reduce((s,v)=>s+v.min,0)/n),
        max:ipm_intervals.some(v=>v.max==null)?100:ipmToScore(ipm_intervals.reduce((s,v)=>s+v.max,0)/n)};
      min+=weight*category_interval.min;max+=weight*category_interval.max;
      frequency_score=frequency_score==null||category_score==null?null:frequency_score+weight*category_score;
      category_breakdown[category]={source_ids,ipm_values,ipm_intervals,category_ipm,category_score,category_weight:weight,category_interval,files_count:n,available:category_ipm!=null};
    }
    return {frequency_score:frequency_score==null?null:Math.min(100,frequency_score),
      frequency_interval:{min:Math.min(100,min),max:categories.length?Math.min(100,max):100},...aggregateIpmFromBreakdown(category_breakdown),category_breakdown};
  };
}
export function validIndexFrequency(score,interval){
  const valid=n=>typeof n==='number'&&Number.isFinite(n)&&n>=0&&n<=100;
  if(interval===undefined)return valid(score);
  if(!interval||!valid(interval.min)||!valid(interval.max)||interval.min>interval.max)return false;
  return score===null||(valid(score)&&Math.abs(score-interval.min)<1e-8&&Math.abs(score-interval.max)<1e-8);
}
