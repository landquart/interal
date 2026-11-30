import { digest } from '../historical-analysis-stage-4.3/graph.mjs';

const methodology = 'https://chatgpt.com/library?file_id=libfile_e3b168fb293881919d8290979ec1dc9f&account_id=personal';
const sourceRows = [
  ['method', 'Методология Интераля', 'редакция 29.11.2026, с. 26–27', methodology,
    'Normative shared models for regulation and regulationism, interaction and interactive.'],
  ['regulation', 'Online Etymology Dictionary', 'regulation (n.)', 'https://www.etymonline.com/word/regulation',
    'English action noun formed from regulate.'],
  ['regulator', 'Online Etymology Dictionary', 'regulator (n.)', 'https://www.etymonline.com/word/regulator',
    'Agent noun in Latin form from regulate.'],
  ['regulationist', 'English Wiktionary', 'regulationist, Etymology', 'https://en.wiktionary.org/wiki/regulationist',
    'Transparent derivative regulation + -ist.'],
  ['deregulate', 'Online Etymology Dictionary', 'deregulate (v.)', 'https://www.etymonline.com/word/deregulate',
    'Privative de- plus regulate. Documents deregulation in the same branch.'],
  ['reregulate', 'English Wiktionary', 'reregulate, Etymology', 'https://en.wiktionary.org/wiki/reregulate',
    'Iterative re- plus regulate.'],
  ['animation', 'Online Etymology Dictionary', 'animation (n.)', 'https://www.etymonline.com/word/animation',
    'English borrowing of the Latin action noun formed on the participial stem of animare.'],
  ['animator', 'Online Etymology Dictionary', 'animator (n.)', 'https://www.etymonline.com/word/animator',
    'English borrowing of a Latin agent noun from animare.'],
  ['interact', 'Online Etymology Dictionary', 'interact (v.)', 'https://www.etymonline.com/word/interact',
    'Reciprocal verb based on inter- and act.'],
  ['interaction', 'Online Etymology Dictionary', 'interaction (n.)', 'https://www.etymonline.com/word/interaction',
    'The noun is given as inter- plus action.'],
  ['interactive', 'Online Etymology Dictionary', 'interactive (adj.)', 'https://www.etymonline.com/word/interactive',
    'The adjective is derived from interact, with active serving as possible analogical model.'],
  ['ness-kind', 'Online Etymology Dictionary', 'kindness (n.), linked unkindness entry', 'https://www.etymonline.com/word/kindness',
    'Kindness combines kind and -ness. Unkindness has alternatives un- plus kindness and unkind plus -ness.'],
  ['ness-dark', 'Online Etymology Dictionary', 'darkness (n.)', 'https://www.etymonline.com/word/darkness',
    'Darkness combines dark and -ness in its English history.'],
  ['de-verb', 'Duden', 'deregulieren, Herkunft und Grammatik', 'https://www.duden.de/rechtschreibung/deregulieren',
    'Privative de- plus regulieren, with listed inflected forms.'],
  ['de-noun', 'Duden', 'Deregulierung, Bedeutung', 'https://www.duden.de/rechtschreibung/Deregulierung',
    'Action noun from deregulieren.'],
  ['de-ung', 'Duden', 'Regulierung, Bedeutung und Grammatik', 'https://www.duden.de/rechtschreibung/Regulierung',
    'Nominalization of regulieren. The plural Regulierung(en) is an inflection.'],
  ['de-ion', 'Duden', 'Regulation, Herkunft', 'https://www.duden.de/rechtschreibung/Regulation',
    'Separate nominal derivative of regulieren with -ation.'],
  ['de-pan', 'Duden', 'Panierung, Bedeutung', 'https://www.duden.de/rechtschreibung/Panierung',
    'Panierung nominalizes panieren in the culinary sense.'],
  ['fr-sonner', 'TLFi/CNRTL', 'sonner, étymologie', 'https://www.cnrtl.fr/etymologie/sonner',
    'French verb continues Latin sonare.'],
  ['fr-sonnerie', 'TLFi/CNRTL', 'sonnerie, étymologie', 'https://www.cnrtl.fr/etymologie/sonnerie',
    'Sonnerie is formed from sonner with the suffix -erie.'],
  ['fr-ment', 'TLFi/CNRTL', 'règlement, étymologie', 'https://www.cnrtl.fr/etymologie/r%C3%A8glement',
    'Règlement is derived from régler with -ment, including the rule/regulation reading.'],
  ['fr-saler', 'TLFi/CNRTL', 'saler, étymologie', 'https://www.cnrtl.fr/etymologie/saler',
    'Historical salt verb built from Latin sal. Conjugation changes and inheritance lead to French saler and Spanish salar.'],
  ['fr-saliere', 'Académie française', '9e édition, salière, PDF p. 26', 'https://www.academie-francaise.fr/sites/academie-francaise.fr/files/da_ndeg7_du_5_decembre_2018_de_sabelle_a_savoir.pdf#page=26',
    'The feminine noun follows old salier from Latin salarius, first derived from sal.'],
  ['es-reglamento', 'Wiktionary and RAE/ASALE', 'reglamento, Etymology and DLE noun entry', 'https://en.wiktionary.org/wiki/reglamento',
    'The noun is analyzed as reglar plus -mento and denotes a body of rules.'],
  ['es-reglamentar', 'Wikcionario and RAE/ASALE', 'reglamentar, Etimología', 'https://es.wiktionary.org/wiki/reglamentar',
    'The verb is based on reglamento and means to subject to a reglamento.'],
  ['es-reglamentacion', 'RAE/ASALE', 'reglamentación, definición', 'https://dle.rae.es/reglamentaci%C3%B3n',
    'The word denotes the action and effect of reglamentar.'],
  ['it-saliera', 'Treccani', 'saliera, etimologia', 'https://www.treccani.it/vocabolario/saliera/',
    'The container noun is derived from sale on a French model.'],
  ['it-salamoia', 'Treccani', 'salamoia, etimologia', 'https://www.treccani.it/vocabolario/salamoia/',
    'The word continues a Late Latin compound of sal and muria.'],
  ['it-salamoiare', 'Treccani', 'salamoiare, etimologia', 'https://www.treccani.it/vocabolario/salamoiare/',
    'The verb is a further derivative of salamoia.'],
  ['son-en', 'Online Etymology Dictionary', 'sonnet (n.)', 'https://www.etymonline.com/word/sonnet',
    'English borrowed from French or directly from Italian. The Old Provençal noun is given as a diminutive of son.'],
  ['son-de', 'Duden', 'Sonett, Herkunft', 'https://www.duden.de/rechtschreibung/Sonett',
    'German is borrowed from Italian sonetto in the poetic sense.'],
  ['son-fr', 'Académie française', '9e édition, sonnet', 'https://www.dictionnaire-academie.fr/article/A9S2125',
    'Modern French borrowed the poem term from Italian, whose source is Old Provençal sonet.'],
  ['son-es', 'RAE/ASALE', 'DLE, soneto, etimología', 'https://dle.rae.es/soneto',
    'Spanish through Italian and Old Provençal, with the older diminutive referred to Old French son.'],
  ['son-it', 'Treccani', 'sonetto, etimologia', 'https://www.treccani.it/vocabolario/sonetto/',
    'Italian follows Old Provençal sonet and Old French sonet, a derivative of son.'],
  ['son-ru', 'Фасмер', 'сонет, этимология', 'https://gufo.me/dict/vasmer/%D1%81%D0%BE%D0%BD%D0%B5%D1%82',
    'Russian through Italian sonetto, historically related to Old French sonet from son.'],
  ['es-salario', 'RAE/ASALE', 'DLE, salario, etimología', 'https://dle.rae.es/salario',
    'Spanish continues Latin salarium, derived from sal.'],
  ['en-dental', 'Online Etymology Dictionary', 'dental (adj.)', 'https://www.etymonline.com/word/dental',
    'The adjective is from French dental or Medieval Latin dentalis, from Latin dens with oblique stem dent-.'],
  ['en-manual', 'Online Etymology Dictionary', 'manual (adj. and n.)', 'https://www.etymonline.com/word/manual',
    'The adjective follows Latin manualis from manus. The handbook noun follows the neuter of the adjective through French.'],
  ['ru-pan', 'БТС под редакцией С. А. Кузнецова', 'панировка, первое и второе значения', 'https://gufo.me/dict/kuznetsov/%D0%BF%D0%B0%D0%BD%D0%B8%D1%80%D0%BE%D0%B2%D0%BA%D0%B0',
    'Панировка обозначает действие от панировать и материал для него. Словарь фиксирует панировочный во втором значении.']
];

const roles = new Map([
  ['en-reg-ation', ['en', 'suffix', 'ation', 'action or result of regulating']],
  ['en-reg-ator', ['en', 'suffix', 'ator', 'agent or instrument of regulating']],
  ['en-reg-de', ['en', 'prefix', 'de', 'removal of regulatory control', ['de-'], ['regul']]],
  ['en-reg-re', ['en', 'prefix', 're', 'renewed regulation', ['re-']]],
  ['en-ism', ['en', 'suffix', 'ism', 'doctrine or policy']],
  ['en-ist', ['en', 'suffix', 'ist', 'advocate']],
  ['en-anim-ation', ['en', 'suffix', 'ation', 'action or process of animating']],
  ['en-anim-ator', ['en', 'suffix', 'ator', 'agent of animating']],
  ['en-inter-act', ['en', 'component', 'act', 'reciprocal action', ['action']]],
  ['en-ness-kind', ['en', 'component', 'kind', 'quality of being kind']],
  ['en-ness-dark', ['en', 'component', 'dark', 'state of being dark']],
  ['en-ness-unkind', ['en', 'component', 'unkind', 'quality of being unkind']],
  ['de-reg-de', ['de', 'prefix', 'de', 'removal of regulatory control']],
  ['de-reg-ung', ['de', 'suffix', 'ung', 'action or process of regulating']],
  ['de-reg-ation', ['de', 'suffix', 'ation', 'action or process of regulating']],
  ['fr-pan-verb', ['fr', 'verbalization', 'paner', 'verbalization meaning coat with bread']],
  ['de-pan-verb', ['de', 'verbalization', 'panieren', 'culinary verbalization inherited through French']],
  ['ru-pan-verb', ['ru', 'verbalization', 'панировать', 'culinary verbalization inherited through French and German']],
  ['fr-pan-ure', ['fr', 'suffix', 'ure', 'result or material from breading']],
  ['de-pan-ung', ['de', 'suffix', 'ung', 'action or result of breading']],
  ['ru-pan-ovk', ['ru', 'suffix', 'овк', 'action or material from breading']],
  ['ru-pan-ochn', ['ru', 'suffix', 'очн', 'relating to breading material']],
  ['fr-son-erie', ['fr', 'suffix', 'erie', 'ringing, or a mechanism producing a ring']],
  ['fr-reg-ment', ['fr', 'suffix', 'ment', 'action, result or rule produced by setting']],
  ['fr-sal-verb', ['fr', 'verbalization', 'saler', 'verbalization meaning apply salt']],
  ['fr-sal-arius', ['fr', 'suffix', 'arius', 'relation to salt', ['ier', 'ière']]],
  ['es-sal-ero', ['es', 'suffix', 'ero', 'container for salt', ['-ero'], ['sal']]],
  ['es-sal-verb', ['es', 'verbalization', 'salar', 'verbalization meaning apply salt']],
  ['es-reg-mento', ['es', 'suffix', 'mento', 'body of rules', ['ment']]],
  ['es-reg-acion', ['es', 'suffix', 'ación', 'action or result of enacting rules']],
  ['it-sal-verb', ['it', 'verbalization', 'salare', 'verbalization meaning apply salt']],
  ['it-sal-atura', ['it', 'suffix', 'atura', 'process or result of salting']],
  ['it-sal-iera', ['it', 'suffix', 'iera', 'container for salt']],
  ['it-sal-muria', ['it', 'component', 'muria', 'brine in the Latin compound']],
  ...['en', 'de', 'fr', 'es', 'it', 'ru'].map(language => [language + '-son-et',
    [language, 'suffix', 'et', 'diminutive referring to a short song', ['ett', 'etto', 'ет']]]),
  ['es-sal-arium', ['es', 'suffix', 'arium', 'salt allotment or money associated with salt']],
  ['en-dent-al', ['en', 'suffix', 'al', 'pertaining to teeth']],
  ['en-manu-al', ['en', 'suffix', 'al', 'pertaining to the hand']],
  ['en-manu-ly', ['en', 'suffix', 'ly', 'in the stated manner']]
]);

export const components = [...roles].map(([id, [language, role, form, fn, aliases, elements]]) =>
  ({ id, language, role, form, function: fn, aliases: aliases ?? [], elements: elements ?? [] }));

export function documentaryGraph(historical) {
  const nodes = [], edges = [], marks = [];
  const evidence = sourceRows.map(([name, source, locator, url, note]) => {
    const raw = { url, note };
    return { id: 'm48:' + name, source, version: 'entry consultation 2026-11-30', locator,
      authority: 'documentary', sha256: digest(raw), raw };
  });
  const historicalEdges = new Map(historical.edges.map(row => [row.id, row]));
  const n = (id, language, form, branch, kind = 'lexeme') => {
    nodes.push({ id: 'm48:' + id, language, form, branch, kind });
    return 'm48:' + id;
  };
  function mark(edge, element, language, component, ids, rationale, independentPrefix = false) {
    marks.push({ edge, element, language, component, evidence: ids, rationale,
      ...(component === null ? { transparent: true } : {}), ...(independentPrefix ? { independentPrefix } : {}) });
  }
  function link(id, from, to, sources, rationale, options = {}) {
    const fullId = 'm48:' + id;
    const ids = sources.map(source => 'm48:' + source);
    const type = options.type ?? 'derivation';
    edges.push({ id: fullId, from, to, type, status: 'proven', direction: 'base_to_result', evidence: ids,
      ...(type === 'composition' ? { componentRole: 'documented_co_component' } : {}),
      ...(type === 'derivation' ? { formation: options.formation ?? (options.prefix ? 'prefixal' : 'suffixal') } : {}),
      review: { reviewer: 'Interal stage 4.8 documentary review', rationale } });
    if (['derivation', 'composition'].includes(type)) {
      mark(fullId, options.element, options.language, options.component ?? null, ids, rationale, options.prefix);
    }
    return fullId;
  }
  const suffix = (id, from, to, src, element, language, component, rationale = 'Documented forward derivation.') =>
    link(id, from, to, src, rationale, { element, language, component });
  const compound = (id, from, to, src, element, language, component, rationale) =>
    link(id, from, to, src, rationale, { element, language, component, type: 'composition' });
  const inflection = (id, from, to, src) => link(id, from, to, src, 'Documented form of the same lemma.', { type: 'inflection' });

  const enReg = 'en-regulate';
  const reg = word => n('en-' + word, 'en', word, 'rules');
  const regulation = reg('regulation'), regulator = reg('regulator'), regulationism = reg('regulationism');
  const regulationist = reg('regulationist'), deregulation = reg('deregulation'), reregulate = reg('reregulate');
  suffix('regulation', enReg, regulation, ['regulation', 'method'], 'regul', 'en', 'en-reg-ation',
    'The regulating verb is the base relative to regul. The action nominalizer supplies the first meaningful derivational distinction.');
  suffix('regulator', enReg, regulator, ['regulator'], 'regul', 'en', 'en-reg-ator');
  suffix('regulationism', regulation, regulationism, ['method'], 'regul', 'en', 'en-ism');
  suffix('regulationist', regulation, regulationist, ['regulationist'], 'regul', 'en', 'en-ist');
  suffix('deregulation', 'en-deregulate', deregulation, ['deregulate'], 'regul', 'en', 'en-reg-ation');
  link('reregulate', enReg, reregulate, ['reregulate'], 'Independent iterative prefix.', {
    prefix: true, element: 'regul', language: 'en', component: 'en-reg-re'
  });
  const enPlural = n('en-regulations', 'en', 'regulations', 'rule', 'form');
  inflection('en-regulations', regulation, enPlural, ['regulation']);

  const animare = n('la-animare', 'la', 'animare', 'enliven');
  const participial = n('la-animat', 'la', 'animat', 'enliven', 'stem');
  link('anim-stem', animare, participial, ['animation', 'animator'], 'Participial stem is an intermediate base.',
    { type: 'other_derived_stem' });
  for (const [word, latin, component] of [['animation', 'animatio', 'en-anim-ation'], ['animator', 'animator', 'en-anim-ator']]) {
    const native = n('la-' + latin, 'la', latin, 'enliven');
    const borrowing = n('en-' + word, 'en', word, 'enliven');
    suffix('la-formation-' + word, participial, native, [word], 'anim', 'en', component);
    link('en-borrow-' + word, native, borrowing, [word], 'The borrowing retains the Latin formation.', { type: 'borrowing' });
  }

  const inter = n('en-inter', 'en', 'inter-', 'inter', 'affix');
  const interact = n('en-interact', 'en', 'interact', 'inter'), interaction = n('en-interaction', 'en', 'interaction', 'inter');
  const interactive = n('en-interactive', 'en', 'interactive', 'inter');
  compound('interact', inter, interact, ['interact', 'method'], 'inter', 'en', 'en-inter-act', 'Act is the first independent component.');
  compound('interaction', inter, interaction, ['interaction', 'method'], 'inter', 'en', 'en-inter-act',
    'The action constituent contains act. Its nominal extension is secondary relative to inter.');
  suffix('interactive', interact, interactive, ['interactive'], 'inter', 'en', null, 'The adjectival extension follows the act component.');

  const ness = n('en-ness', 'en', '-ness', 'ness', 'affix');
  const kindness = n('en-kindness', 'en', 'kindness', 'ness'), darkness = n('en-darkness', 'en', 'darkness', 'ness');
  const unkindness = n('en-unkindness', 'en', 'unkindness', 'ness');
  compound('kindness', ness, kindness, ['ness-kind'], 'ness', 'en', 'en-ness-kind', 'The affix attaches to the adjective kind.');
  compound('darkness', ness, darkness, ['ness-dark'], 'ness', 'en', 'en-ness-dark', 'The affix attaches to the adjective dark.');
  compound('unkindness-direct', ness, unkindness, ['ness-kind'], 'ness', 'en', 'en-ness-unkind',
    'One dictionary analysis has unkind as the producing base.');
  suffix('unkindness-indirect', kindness, unkindness, ['ness-kind'], 'ness', 'en', null,
    'The alternative prefixes un- to the existing noun kindness. Relative to -ness the first base remains kind.');

  const dreg = word => n('de-' + word.toLowerCase(), 'de', word, 'de-rules');
  const deRegulieren = dreg('regulieren'), deDeregulieren = dreg('deregulieren');
  const deRegulierung = dreg('Regulierung'), deRegulation = dreg('Regulation'), deDeregulierung = dreg('Deregulierung');
  link('de-prefix', deRegulieren, deDeregulieren, ['de-verb'], 'Independent privative derivative.', {
    prefix: true, element: 'regul', language: 'de', component: 'de-reg-de'
  });
  suffix('de-ung', deRegulieren, deRegulierung, ['de-ung'], 'regul', 'de', 'de-reg-ung');
  suffix('de-ion', deRegulieren, deRegulation, ['de-ion'], 'regul', 'de', 'de-reg-ation');
  suffix('de-deregulierung', deDeregulieren, deDeregulierung, ['de-noun'], 'regul', 'de', 'de-reg-ung');
  inflection('de-regulierungen', deRegulierung,
    n('de-regulierungen', 'de', 'Regulierungen', 'de-rules', 'form'), ['de-ung']);

  suffix('de-panierung', 'de-panieren', n('de-panierung', 'de', 'Panierung', 'bread'), ['de-pan'], 'pan', 'de', 'de-pan-ung');
  const ruBreading = n('ru-panirovka', 'ru', 'панировка', 'bread');
  suffix('ru-panovk', 'ru-panir', ruBreading, ['ru-pan'], 'pan', 'ru', 'ru-pan-ovk');
  suffix('ru-panochn', ruBreading, n('ru-panirovochny', 'ru', 'панировочный', 'bread'), ['ru-pan'], 'pan', 'ru', 'ru-pan-ochn');

  const sonare = n('la-sonare', 'la', 'sonare', 'fr-sound'), sonner = n('fr-sonner', 'fr', 'sonner', 'fr-sound');
  link('fr-sonner', sonare, sonner, ['fr-sonner'], 'Inherited verb, no separate lexical formation on this link.', { type: 'inheritance' });
  suffix('fr-sonnerie', sonner, n('fr-sonnerie', 'fr', 'sonnerie', 'fr-sound'), ['fr-sonnerie'], 'son', 'fr', 'fr-son-erie');
  suffix('fr-reglement', n('fr-regler', 'fr', 'régler', 'fr-rules'), n('fr-reglement', 'fr', 'règlement', 'fr-rules'),
    ['fr-ment'], 'regul', 'fr', 'fr-reg-ment');

  const laSal = n('la-sal', 'la', 'sal', 'salting-history'), laSalare = n('la-salare', 'la', '*salare', 'salting-history');
  const laSalarius = n('la-salarius', 'la', 'salarius', 'salting-history');
  const salVerbalization = suffix('sal-verbalization', laSal, laSalare, ['fr-saler'], 'sal', 'fr', 'fr-sal-verb');
  mark(salVerbalization, 'sal', 'es', 'es-sal-verb', ['m48:fr-saler'], 'The inherited Spanish verb continues the same salt formation.');
  suffix('fr-sal-arius', laSal, laSalarius, ['fr-saliere'], 'sal', 'fr', 'fr-sal-arius');
  link('fr-saler', laSalare, n('fr-saler', 'fr', 'saler', 'salting-history'), ['fr-saler'],
    'Inherited salt verb. Conjugation adaptation does not add a separate model.', { type: 'inheritance' });
  link('es-salar', laSalare, n('es-salar', 'es', 'salar', 'salting-history'), ['fr-saler'],
    'Inherited salt verb, scoped to the salting sense.', { type: 'inheritance' });
  link('fr-saliere', laSalarius, n('fr-saliere', 'fr', 'salière', 'salting-history'), ['fr-saliere'],
    'Historical continuation through salier and its feminine form.', { type: 'inheritance' });
  suffix('es-reglamento', n('es-reglar', 'es', 'reglar', 'es-rules'), n('es-reglamento', 'es', 'reglamento', 'es-rules'),
    ['es-reglamento'], 'regul', 'es', 'es-reg-mento');
  const esReglamentar = n('es-reglamentar', 'es', 'reglamentar', 'es-rules');
  suffix('es-reglamentar', 'm48:es-reglamento', esReglamentar, ['es-reglamentar'], 'regul', 'es', null,
    'Denominal verb follows the -mento formation.');
  suffix('es-reglamentacion', esReglamentar, n('es-reglamentacion', 'es', 'reglamentación', 'es-rules'),
    ['es-reglamentacion'], 'regul', 'es', 'es-reg-acion');

  suffix('it-saliera', 'it-sale', n('it-saliera', 'it', 'saliera', 'salt'), ['it-saliera'], 'sal', 'it', 'it-sal-iera');
  const laBrine = n('la-salmuria', 'la', 'salmuria', 'salting-history');
  const itBrine = n('it-salamoia', 'it', 'salamoia', 'salting-history');
  compound('la-salmuria', laSal, laBrine, ['it-salamoia'], 'sal', 'it', 'it-sal-muria', 'Latin compound preserving muria.');
  link('it-salamoia', laBrine, itBrine, ['it-salamoia'], 'Italian continuation of the compound.', { type: 'inheritance' });
  suffix('it-salamoiare', itBrine, n('it-salamoiare', 'it', 'salamoiare', 'salting-history'), ['it-salamoiare'],
    'sal', 'it', null, 'Later verbalization follows the compound component.');

  const oldFrenchSound = n('fro-son', 'fro', 'son', 'sound');
  const oldFrenchSong = n('fro-sonet', 'fro', 'sonet', 'sound');
  const occitanSound = n('pro-son', 'pro', 'son', 'sound');
  const occitanSong = n('pro-sonet', 'pro', 'sonet', 'sound');
  const itSonnet = n('it-sonetto', 'it', 'sonetto', 'sound');
  const frSonnet = n('fr-sonnet', 'fr', 'sonnet', 'sound');
  const enSonnet = n('en-sonnet', 'en', 'sonnet', 'sound');
  const borrow = (id, from, to, sources, rationale) => link(id, from, to, sources, rationale, { type: 'borrowing' });
  link('old-french-son', 'la-sonus', oldFrenchSound, ['son-es', 'son-it'], 'Historical sound noun.', { type: 'inheritance' });
  link('occitan-son', 'la-sonus', occitanSound, ['son-en'], 'Historical sound or song noun.', { type: 'inheritance' });
  const firstSonet = suffix('old-french-diminutive', oldFrenchSound, oldFrenchSong, ['son-es', 'son-it'], 'son', 'fr', 'fr-son-et');
  const occitanSonet = suffix('occitan-diminutive', occitanSound, occitanSong, ['son-en'], 'son', 'en', 'en-son-et');
  for (const language of ['en', 'de', 'fr', 'es', 'it', 'ru']) {
    if (language !== 'fr') mark(firstSonet, 'son', language, language + '-son-et', ['m48:son-es'],
      'Source-language diminutive continues in the national borrowing.');
    if (language !== 'en') mark(occitanSonet, 'son', language, language + '-son-et', ['m48:son-en'],
      'Alternative location of the same diminutive in the earliest chain.');
  }
  borrow('occitan-song', oldFrenchSong, occitanSong, ['son-es', 'son-it'], 'One account gives Old French as the donor.');
  borrow('it-sonetto', occitanSong, itSonnet, ['son-it'], 'Cited source for the Italian word.');
  borrow('fr-sonnet', itSonnet, frSonnet, ['son-fr'], 'Learned return borrowing in the poem sense.');
  borrow('en-sonnet-from-fr', frSonnet, enSonnet, ['son-en'], 'French intermediary is documented as possible.');
  borrow('en-sonnet-from-it', itSonnet, enSonnet, ['son-en'], 'Direct Italian borrowing is also documented as possible.');
  for (const [language, word] of [['de', 'Sonett'], ['es', 'soneto'], ['ru', 'сонет']]) {
    const target = n(language + '-sonnet', language, word, 'sound');
    borrow(language + '-sonnet', itSonnet, target, ['son-' + language], 'National continuation of the poetic noun.');
  }

  const salarium = n('la-salarium', 'la', 'salarium', 'salting-history');
  suffix('salarium', laSal, salarium, ['es-salario'], 'sal', 'es', 'es-sal-arium');
  borrow('es-salario', salarium, n('es-salario', 'es', 'salario', 'salting-history'), ['es-salario'], 'Learned continuation.');
  const latinDent = n('la-dens', 'la', 'dens', 'tooth'), dentalis = n('la-dentalis', 'la', 'dentalis', 'tooth');
  const frenchDental = n('fr-dental', 'fr', 'dental', 'tooth'), englishDental = n('en-dental', 'en', 'dental', 'tooth');
  suffix('dentalis', latinDent, dentalis, ['en-dental'], 'dent', 'en', 'en-dent-al');
  borrow('fr-dental', dentalis, frenchDental, ['en-dental'], 'French branch of the learned adjective.');
  borrow('en-dental-from-fr', frenchDental, englishDental, ['en-dental'], 'Documented possible French donor.');
  borrow('en-dental-from-la', dentalis, englishDental, ['en-dental'], 'Documented possible Medieval Latin donor.');

  const manus = n('la-manus', 'la', 'manus', 'hand'), manualis = n('la-manualis', 'la', 'manualis', 'hand');
  const manual = n('en-manual', 'en', 'manual', 'hand');
  suffix('manualis', manus, manualis, ['en-manual'], 'manu', 'en', 'en-manu-al');
  borrow('en-manual-adj', manualis, manual, ['en-manual'], 'Learned adjective about the hand.');
  suffix('en-manually', manual, n('en-manually', 'en', 'manually', 'hand'), ['en-manual'], 'manu', 'en', 'en-manu-ly');
  // The documented adjective and handbook noun receive distinct graph nodes.
  // Only the first formation is shared.
  const manuale = n('la-manuale', 'la', 'manuale', 'hand');
  link('la-manuale', manualis, manuale, ['en-manual'], 'The handbook reading begins with a nominalized neuter.',
    { element: 'manu', language: 'en', component: null });
  borrow('en-manual-noun', manuale, n('en-manual-noun', 'en', 'manual', 'hand'), ['en-manual'], 'Transmission through French manuel.');

  for (const [edge, element, language, component, rationale] of [
    ['fr-bread-verb', 'pan', 'fr', 'fr-pan-verb', 'The bread noun becomes a verb meaning coat in bread.'],
    ['fr-bread-verb', 'pan', 'de', 'de-pan-verb', 'The documented French culinary formation is transmitted to German.'],
    ['fr-bread-verb', 'pan', 'ru', 'ru-pan-verb', 'The documented French culinary formation is transmitted through German.'],
    ['fr-panure', 'pan', 'fr', 'fr-pan-ure', 'The noun suffix is secondary relative to the bread-to-verb transition.'],
    ['it-salt-verb', 'sal', 'it', 'it-sal-verb', 'The lexical verbalization precedes any later nominal derivative.'],
    ['it-salt-noun', 'sal', 'it', 'it-sal-atura', 'The action noun follows the already documented salt verb.']
  ]) mark(edge, element, language, component, historicalEdges.get(edge).evidence, rationale);
  return { nodes, edges, evidence, marks };
}
