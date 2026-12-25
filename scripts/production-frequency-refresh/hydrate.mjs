import {LANGUAGE_SOURCES,BASE_CATEGORY_WEIGHTS} from '../../associativvordes/js/config-frequency-sources.js';
import {meanNonZero,ipmToScore} from '../../associativvordes/js/frequency-loader.js';
export function hydrateFrequencyMember(member,language) {
  if (!member.fp30) return member;
  const [frequency_entry_id,observations,frequency_score,min,max]=member.fp30;
  const sources=[], category_breakdown={};let i=0;
  for (const [category,descriptors] of Object.entries(LANGUAGE_SOURCES[language])) {
    const ipm_values=[],ipm_intervals=[],source_ids=[];
    for (const s of descriptors) {
      const file=s.file||s, id=category+'/'+file, observed=observations[i++], truncated=s.complete===false||/min\d+|top\d+/i.test(file);
      source_ids.push(id);
      if(observed!=null)sources.push({file,id,category,ipm:observed});
      const v=observed??(truncated?null:0);
      ipm_values.push(v);ipm_intervals.push({min:v??0,max:v});
    }
    const category_ipm=meanNonZero(ipm_values);
    category_breakdown[category]={source_ids,ipm_values,ipm_intervals,files_count:ipm_values.length,category_ipm,category_score:ipmToScore(category_ipm),category_weight:BASE_CATEGORY_WEIGHTS[category],available:category_ipm!=null,category_interval:{min:ipmToScore(ipm_intervals.reduce((a,x)=>a+x.min,0)/ipm_values.length),max:ipm_intervals.some(x=>x.max==null)?100:ipmToScore(category_ipm)}};
  }
  if(i!==observations.length)throw Error('Incompatible family frequency source dictionary');
  const {fp30,...structural}=member;
  const combined_ipm=frequency_score==null?null:Object.values(category_breakdown).reduce((t,c)=>t+c.category_ipm*c.category_weight,0);
  return {...structural,frequency_entry_id,combined_ipm,frequency_score,frequency_interval:{min,max},sources,category_breakdown};
}
