import { finalizeCandidateOrdering, selectBestFinalModels } from './qwen-client.js';
// Frequency-review gate is separate from the protected calculation and
// normative-validation implementation. Candidates remain available for review.
export function selectFrequencyCertifiedFinalModels(candidates, limit) {
  return selectBestFinalModels((Array.isArray(candidates)?candidates:[]).filter(c=>!c.frequency_review_required),limit);
}
export function finalizeFrequencyCertifiedOrdering(candidates,limit){
  const source=Array.isArray(candidates)?candidates:[];
  return [...finalizeCandidateOrdering(source.filter(c=>!c.frequency_review_required),limit),
    ...source.filter(c=>c.frequency_review_required).map(c=>({...c,selected:false}))];
}
