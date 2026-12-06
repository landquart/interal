"""One numbered publisher article, exact archive branch, and manually checked related senses."""
from lxml import html
import re,unicodedata
CURATED={
'abstention':("Acte ou attitude d'une pers. s'interdisant volontairement","TLFi groups voluntary non-participation, legal recusation, and voluntary foregoing of pleasure under the same general concept."),
'accréditer':('Le mettre en crédit','Literal status accreditation and making plausible are covered by one TLFi article: accreditation of person versus giving credit to a claim.'),
'dictature':('Dignité, fonction de dictateur','Exact ancient political office and extended modern regime are linked by the explicit TLFi extension marker; term of tenure and metaphorical pressure are transparent downstream metonymy/metaphor.'),
'diversion':("Opération stratégique consistant à détourner l'ennemi","Distraction of an adversary and diverting attention/worry of an individual are marked transferred applications of the same diverting-event noun in TLFi."),
'dormance':('Mécanisme physiologique permettant à un organisme vivant de cesser toute ou une partie de son activité','Both frozen plant readings describe the same biological suppression/rest cycle; TLFi single physiology article unites them, no second head or plant homograph.'),
'gratuité':("Fait d'être gratuit",'TLFi groups monetary free access and theological unmerited grace under the same abstract noun, expressly marks second extension. Same national gratuit base and documented unaffected POS.'),
'nutrition':("Ensemble des actes d'assimilation et de désassimilation","The process is the exact archive; nutrition as the science studying diet/metabolism is naming that process's field. TLFi groups physiological application with science of nutrition and both frozen witnesses in one head."),
'segmentation':('Division en segments','Embryological division and memory division into sections are domain applications of the same nominalized process; the preserved archive is general division into segments.'),
'temporisation':('Fait de différer une décision','TLFi delay in deciding and specialized technical timing/relais are under one head and marked special applications of postponing/delaying.'),
'réclamation':("Action de s'adresser à une autorité pour faire respecter un droit","The complaint and formal redress request are examples under TLFi A same lexical root; the article expressly includes clients within this definition."),
'réquisition':('Action de requérir','Official order is specialized act/result of requesting/commanding under TLFi, distinct uses but not independent donor branch.'),

'compenser':('Faire équilibre à un fait ou un effet', 'Restoring equilibrium and offsetting a loss are two realizations of one verb; TLFi places both below its offset/equilibrium definition.'),
'corruptible':('Capable de se corrompre', 'Same capacity-to-be-corrupted adjective; TLFi A physical decay, B expressly figurative, including moral corruption.'),
'dignitaire':("Homme revêtu d'une dignité", 'The two recast frozen readings differ only in paraphrase of office/dignity; no second lexical item.'),
'fragmentation':('Action de fragmenter', 'Concrete materials and abstract entities explicitly split under the same TLFi action-of-fragmenting umbrella.'),
'gratuitement':('Sans contrepartie pécuniaire', 'TLFi maps both no-payment and no-ground readings under one GRATIS-derived adverb; the archived lack of payment is A.1, the figurative variant is not a same-spelling independent borrowing.'),
'hétérogénéité':('Caractère, qualité de ce qui est hétérogène', 'Same quality of heterogeneous constitution, with physical/spatial specialized applications, not replacement of head.'),
'inflexible':("Qui n'est pas flexible", 'TLFi A literal unbendable (archive); B figurative unyielding; one adjective, not a homonymous morphology.'),
'inspecter':('Examiner et visiter en qualité', 'TLFi official examination and more general careful examination are the same verb; verified second explicit branch below separately.'),
'miraculeusement':('Par un miracle', 'TLFi A in the religious sense equals archive directly; unexpected outcome is figurative transfer of same adverb.'),
'proclamation':('Action de faire connaître ou reconnaître par une déclaration publique', 'Public act of proclaiming plus result/written act (metonymy), one publisher noun.'),
'rectangulaire':('Qui forme un angle droit', 'TLFi A independently lists right-angle notation and the related rectangle-shaped sense, under one geometric adjective.'),
'unanimité':('soient toutes du mêmes avis', 'General agreement all persons and unanimous vote are different contexts of same all-agree noun.'),
'valider':('Rendre ou déclarer valide', 'The archive matches literal action; confirming/ratifying is the same verb, not a homograph.'),
'éjecter':('Projeter, rejeter hors de', 'Physical expulsion (archived) and being rejected/ejected reflect active/passive or reflexive of one verb.'),
}
def norm(s):return re.sub(r'[^\w]+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
def branch(path,w):
    needle,proof=CURATED[w]
    d=html.parse(str(path)); entries=d.xpath('//h2[contains(concat(\' \',normalize-space(@class),\' \'),\' s-entry \')]')
    main=[h for h in entries if re.split(r'[, ]',h.text_content().strip(),maxsplit=1)[0].casefold()==w]
    assert len(main)==1
    text=norm(main[0].getparent().getparent().text_content())
    assert norm(needle) in text, (w,needle)
    if w=='inspecter':
        assert 'examiner attentivement' in text or 'examiner avec attention' in text
    return {'anchor_excerpt':needle,'same_lexical_head_reason':proof}
