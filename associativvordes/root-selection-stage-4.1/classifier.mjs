import { graphemes } from '../../shared/methodology-calculation.mjs';
import { INTERNATIONAL_LANGUAGES, screenCommonIE, screenInternationalism } from './screens.mjs';

const KINDS = new Set(['word', 'normative_root', 'preposition', 'affix']);
const key = value => value.normalize('NFC').toLowerCase();
const lookupForm = (kind, form) => key(kind === 'normative_root' ? form.replace(/(?<=\p{L})-$/u, '') : form);
const text = value => typeof value === 'string' && value.trim().length > 0 && value.trim() === value;
const score = value => Number.isFinite(value) && value >= 0 && value <= 1;

function immutable(value) {
  if (value && typeof value === 'object') {
    Object.values(value).forEach(immutable);
    Object.freeze(value);
  }
  return value;
}

function indexUnique(items, field) {
  const index = new Map();
  for (const row of items) {
    if (!text(row?.[field]) || index.has(row[field])) throw new Error(`Missing or duplicate ${field}`);
    index.set(row[field], row);
  }
  return index;
}

function verifyEvidence(refs, sources) {
  if (!Array.isArray(refs) || !refs.length || refs.some(id => !sources.has(id))) {
    throw new Error('Missing or unknown evidence reference');
  }
}

function verifyReviews(entry, sources) {
  for (const [language, row] of Object.entries(entry.internationalism ?? {})) {
    if (!INTERNATIONAL_LANGUAGES.includes(language) || typeof row.complete !== 'boolean') {
      throw new Error('Invalid internationalism review');
    }
    if (row.complete) verifyEvidence(row.evidence, sources);
    for (const item of row.alternatives ?? []) {
      if (!text(item.form) || !text(item.partOfSpeech) || typeof item.equivalent !== 'boolean') {
        throw new Error('Invalid internationalism alternative');
      }
      verifyEvidence(item.evidence, sources);
    }
  }
  for (const [language, row] of Object.entries(entry.commonIE?.languages ?? {})) {
    if (!['en', 'de', 'fr', 'es', 'it', 'ru', 'el', 'hi', 'fa'].includes(language) ||
      (row.noCorrespondence === true
        ? row.graphic !== undefined || row.phonetic !== undefined || row.cognate !== false
        : !score(row.graphic) || !score(row.phonetic) || ![true, false, null].includes(row.cognate))) {
      throw new Error('Invalid common IE comparison');
    }
    verifyEvidence(row.evidence, sources);
  }
  for (const name of ['semantics', 'wordFormation', 'conflicts']) {
    const check = entry.commonIE?.[name];
    if (!check) continue;
    if (!['pass', 'fail'].includes(check.outcome)) throw new Error('Invalid common IE check');
    verifyEvidence(check.evidence, sources);
  }
}

function morphology(entry, exception) {
  const analysis = entry.analysis;
  if (!analysis) return { status: 'undetermined', reason: 'morphology_unreviewed' };
  const { stem, classVowel, ending, historicalBases = [], prefix = '', suffix = '' } = analysis;
  let regularForm;
  if (entry.partOfSpeech === 'verb') {
    if (!['a', 'e', 'i'].includes(classVowel ?? '') || ending !== 'r' ||
      key(stem + classVowel + ending) !== key(entry.form)) {
      throw new Error(`Inconsistent infinitive analysis for ${entry.sourceId}`);
    }
    if (entry.origin?.language === 'la' && analysis.stemRole !== 'present' && !exception) {
      return { status: 'undetermined', reason: 'latin_present_stem_missing' };
    }
    regularForm = graphemes(stem).length < 2 ? stem + classVowel : stem;
  } else {
    if (!text(stem) || key(prefix + stem + suffix) !== key(entry.form)) {
      throw new Error(`Inconsistent nonverbal analysis for ${entry.sourceId}`);
    }
    regularForm = stem;
  }
  const normativeForm = exception?.normativeForm ?? regularForm;
  return { status: 'resolved', normativeForm, regularForm, exceptionId: exception?.id ?? null,
    historicalBases: historicalBases.filter(base => key(base.form) !== key(normativeForm)) };
}

function chooseType(entry, internationalism, commonIE) {
  const computed = internationalism.outcome === 'pass' ? 'internationalism'
    : internationalism.outcome !== 'fail' ? 'undetermined'
      : commonIE.outcome === 'pass' ? 'common_indo_european'
        : commonIE.outcome === 'fail' ? 'potential_associative' : 'undetermined';
  const ruling = entry.ruling;
  const lexicalType = ruling?.type ?? computed;
  return { lexicalType, computed, ruling: ruling ?? null,
    conflict: Boolean(ruling && ((computed !== 'undetermined' && computed !== lexicalType)
      || (lexicalType === 'internationalism' && internationalism.outcome === 'fail'))) };
}

/**
 * Compile a trusted, versioned, evidence-bearing catalogue. The classifier receives selectors only.
 */
export function createRootClassifier(catalogue) {
  // Keep the catalogue immutable to callers after compilation.
  const { sources, entries, exceptions, declarations = [], version } = immutable(structuredClone(catalogue));
  if (!text(version)) throw new Error('Missing catalogue version');
  const sourceIndex = indexUnique(sources, 'id');
  for (const item of sources) {
    if (!text(item.title) || !text(item.locator)) throw new Error('Missing source provenance');
  }
  const entriesById = indexUnique(entries, 'sourceId');
  indexUnique(exceptions, 'id');
  const byExceptionScope = indexUnique(exceptions, 'sourceId');
  const byForm = new Map();
  const declaredByForm = new Map();
  indexUnique(declarations, 'rootId');
  for (const declaration of declarations) {
    if (!text(declaration.form) || !text(declaration.exceptionId)) throw new Error('Invalid normative declaration');
    verifyEvidence(declaration.evidence, sourceIndex);
    const form = key(declaration.form);
    const candidates = declaredByForm.get(form) ?? [];
    candidates.push(declaration);
    declaredByForm.set(form, candidates);
  }
  const identities = new Map();
  for (const exception of exceptions) {
    if (!entriesById.has(exception.sourceId) || !text(exception.normativeForm)) {
      throw new Error('Invalid exception scope or form');
    }
    verifyEvidence(exception.evidence, sourceIndex);
  }
  for (const entry of entries) {
    if (![entry.form, entry.rootId, entry.lexemeId, entry.senseId, entry.branchId, entry.gloss,
      entry.partOfSpeech, entry.origin?.language, entry.origin?.form].every(text) ||
      !['confirmed', 'provisional', 'unknown'].includes(entry.normativeStatus) ||
      ![true, false, null].includes(entry.standalone)) {
      throw new Error(`Incomplete source identity for ${entry.sourceId}`);
    }
    const identity = JSON.stringify([entry.lexemeId, entry.senseId, entry.branchId]);
    const registeredIdentity = identities.get(entry.rootId);
    if (registeredIdentity && registeredIdentity !== identity) throw new Error(`Conflicting scope for ${entry.rootId}`);
    identities.set(entry.rootId, identity);
    verifyEvidence(entry.evidence, sourceIndex);
    if (entry.analysis) {
      const { stem, historicalBases = [] } = entry.analysis;
      if (typeof stem !== 'string') throw new Error('Missing reviewed stem');
      verifyEvidence(entry.analysis.evidence, sourceIndex);
      for (const base of historicalBases) {
        if (!text(base.form) || !['present', 'supine', 'other'].includes(base.role)) throw new Error('Invalid historical base');
        verifyEvidence(base.evidence, sourceIndex);
      }
    }
    const exception = byExceptionScope.get(entry.sourceId);
    if (exception && !entry.analysis) throw new Error('Exception requires reviewed morphology');
    if (entry.ruling) {
      if (entry.ruling.type !== 'internationalism' || entry.ruling.authority !== 'project_owner') {
        throw new Error('Unsupported normative ruling');
      }
      verifyEvidence(entry.ruling.evidence, sourceIndex);
    }
    if (entry.familyResearchEvidence) verifyEvidence(entry.familyResearchEvidence, sourceIndex);
    verifyReviews(entry, sourceIndex);
    const analysis = morphology(entry, exception);
    const entryForms = [['word', entry.form], ['normative_root', analysis.normativeForm]];
    for (const [kind, form] of entryForms) {
      if (!form) continue;
      const lookup = `${kind}:${lookupForm(kind, form)}`;
      const matches = byForm.get(lookup) ?? [];
      matches.push({ entry, analysis, exception });
      byForm.set(lookup, matches);
    }
  }

  return function classify(request) {
    const { kind, form, sourceId, lexemeId, senseId, branchId, rootId } = request;
    if (!KINDS.has(kind) || !text(form)) throw new Error('Expected a typed, non-empty input form');
    const input = { kind, form, ...(sourceId && { sourceId }), ...(lexemeId && { lexemeId }),
      ...(senseId && { senseId }), ...(branchId && { branchId }), ...(rootId && { rootId }) };
    for (const field of ['sourceId', 'lexemeId', 'senseId', 'branchId', 'rootId']) {
      if (request[field] !== undefined && !text(request[field])) throw new Error(`Invalid ${field} selector`);
    }
    const result = { version, input, status: 'undetermined', lexicalType: 'undetermined',
      rootId: null, normativeForm: null, sourceWord: null, evidence: [] };
    if (kind === 'preposition' || kind === 'affix') {
      return { ...result, status: 'not_applicable', reason: 'route_to_element_methodology' };
    }
    const options = (byForm.get(`${kind}:${lookupForm(kind, form)}`) ?? [])
      .filter(({ entry }) => ['sourceId', 'lexemeId', 'senseId', 'branchId', 'rootId']
        .every(field => input[field] === undefined || entry[field] === input[field]));
    if (!options.length && kind === 'normative_root' && !sourceId && !lexemeId && !senseId && !branchId) {
      const declarations = (declaredByForm.get(lookupForm(kind, form)) ?? []).filter(row => !rootId || rootId === row.rootId);
      if (declarations.length === 1) {
        const [row] = declarations;
        return { ...result, rootId: row.rootId, normativeForm: row.form, exceptionId: row.exceptionId,
          reason: 'normative_form_only', evidence: row.evidence.map(ref => sourceIndex.get(ref)) };
      }
    }
    if (options.length !== 1) {
      return { ...result, reason: options.length ? 'ambiguous_source_word' : 'source_word_unestablished',
        alternatives: options.map(({ entry }) => ({ sourceId: entry.sourceId, senseId: entry.senseId, rootId: entry.rootId })) };
    }
    const [{ entry, analysis, exception }] = options;
    const { sourceId: id, form: word, lexemeId: lexeme, senseId: sense, gloss, partOfSpeech,
      branchId: branch, origin, standalone, normativeStatus } = entry;
    const sourceWord = { id, word, lexemeId: lexeme, senseId: sense, gloss, partOfSpeech,
      branchId: branch, origin, standalone, normativeStatus };
    const annotated = { ...result, sourceWord, morphology: analysis, rootId: entry.rootId,
      historicalRoute: analysis.historicalBases?.map(row => ({ ...row, status: 'requires_correspondence_review' })) ?? [] };
    const evidenceIds = new Set([...entry.evidence, ...(entry.analysis?.evidence ?? []), ...(exception?.evidence ?? [])]);
    const addEvidence = refs => (refs ?? []).forEach(ref => evidenceIds.add(ref));
    const attachEvidence = row => ({ ...row, evidence: [...evidenceIds].sort().map(ref => sourceIndex.get(ref)) });
    if (standalone === false) return attachEvidence({ ...annotated, status: 'excluded', reason: 'bound_morphology' });
    if (standalone !== true || normativeStatus !== 'confirmed') {
      return attachEvidence({ ...annotated, reason: 'standalone_or_normative_status_unestablished' });
    }
    const internationalism = screenInternationalism(word, partOfSpeech, entry.internationalism);
    for (const row of internationalism.languages) {
      addEvidence(row.evidence);
      row.alternatives.forEach(alternative => addEvidence(alternative.evidence));
    }
    const commonIE = internationalism.outcome === 'fail' && !entry.ruling
      ? screenCommonIE(entry.commonIE) : { outcome: 'not_evaluated' };
    commonIE.languages?.forEach(row => addEvidence(row.evidence));
    addEvidence(commonIE.reviewEvidence);
    addEvidence(entry.ruling?.evidence);
    addEvidence(entry.familyResearchEvidence);
    const type = chooseType(entry, internationalism, commonIE);
    const excluded = ['internationalism', 'common_indo_european'].includes(type.lexicalType);
    const status = excluded ? 'excluded'
      : type.lexicalType === 'potential_associative' && analysis.status === 'resolved' ? 'eligible' : 'undetermined';
    const familyResearch = excluded ? 'excluded'
      : status === 'eligible' ? 'eligible' : entry.familyResearchEvidence ? 'requested' : 'pending';
    return attachEvidence({ ...annotated, ...type, status, familyResearch, normativeForm: analysis.normativeForm ?? null,
      reason: excluded ? type.lexicalType : status === 'eligible' ? 'eligible_for_family_research'
        : analysis.reason ?? 'lexical_type_unestablished', screens: { internationalism, commonIE } });
  };
}
