"""One exact DLE article and explicitly reviewed semantically related uses only."""
from pathlib import Path
from importlib.machinery import SourceFileLoader
import sys
m=SourceFileLoader('strict_delta',str(Path(__file__).with_name('es-corpes-strict-delta.py'))).load_module()
LINKS={
'agresión':('Acto de acometer a alguien','The archived act of inflicting harm is DLE 1; military and legal uses specialize the same aggression noun.'),
'altruismo':('Disposición a procurar el bien ajeno','The personal tendency and scientific use for self-sacrifice are explicit human/biological uses of one head.'),
'amonestación':('Acción y efecto de amonestar','Formal warning (including sports) and public announcement are uses of the same head anchored on amonestar, with one DLE lemma.'),
'atento':('Que tiene fija la atención en algo','Attention and courteous attentiveness are linked uses of the same participial adjective.'),
'consecuente':('Que sigue a algo anterior o se deduce de ello','Sequential/logical following, consistency and the technical terms of logic use one same lexical formation; the exact scope is the adjective following.'),
'correcto':('libre de errores o defectos','Lack of error and irreproachable conduct exemplify the same conformance to a rule, under one head.'),
'dislocar':('Sacar algo de su lugar','Literal displacement and figurative displacement of reasoning/sense appear under one verb; archived displacement exact.'),
'emoción':('Alteración del ánimo intensa y pasajera','Excitement is included as an expectant use of the same affect head, literal archive is psychological experience.'),
'erección':('Acción y efecto de erigir o erigirse','Erecting an object and the physical state of being erect are different applications of one raising/making erect nominal head.'),
'erecto':('Enderezado, levantado, rígido','All frozen applications are bodily/geometric cases of being rigid or upright; original article unifies them.'),
'eyectar':('Impulsar con fuerza hacia fuera','Expelling and ejection specifically by a mechanical device are related general vs specialized uses of one verb.'),
'férrico':('Perteneciente o relativo al hierro','General iron relation and specific valence are explicitly the general and chemistry contexts of one learned adjective.'),
'homogeneidad':('Cualidad de homogéneo','Homogeneity and the corresponding property in mathematics are uses of the same quality noun.'),
'independiente':('Que no tiene dependencia, que no depende de otro','General dependence, political autonomy and statistical independence are specialized contexts of nondependence.'),
'monocular':('que se realiza con un solo ojo','One-eye perception and the one-eye instrument are adjacent uses under same mono-ocular adjective.'),
'presentir':('Adivinar algo antes que suceda','Weak intuition and anticipation from signs are directly two definitions of same verb, scope anchored to the second.'),
'repugnancia':('Tedio, aversión a alguien o algo','Disgust and resistance are linked by the aversion general reading; literal nausea expressly references article sense 1a.'),
'reversión':('Acción y efecto de revertir','Turning back and restoration are two related senses, including legal restoration of rights.'),
'secuencial':('Perteneciente o relativo a la secuencia','General sequence relationship and technical serial settings remain related usages of same adjective.'),
'sentimentalismo':('Cualidad de sentimental','The archive and the attitude relying on sentiment are variants of the same adjective-derived noun; no separate spelling.'),
'supervivencia':('Acción y efecto de sobrevivir','Actual surviving and a pension paid to someone surviving its former recipient are a primary event and legal conventionalization.'),
'valoración':('Acción y efecto de valorar','General valuation and a technical titration/assessment are applications of assessing magnitude within the same nominal form.'),

'cognición':('conocimiento','All frozen cognition/process/knowledge senses lie under a single knowledge head; DLE exact definition cross-references conocimiento sense 1.'),
'consecutivo':('se sigue o sucede sin interrupción','Direct succession, consequence, and the particular grammatical value belong to this adjective of following.'),
'constructivo':('Que construye o sirve para construir','Literal construction and constructive/positive figurative transfer are grouped under the same constructivo entry.'),
'contrato':('Pacto o convenio, oral o escrito','The contract and its written record are linked explicitly by the internal DLE reference to sense 1a.'),
'detener':('Interrumpir algo, como una acción o un movimiento','Stopping action, movement, or a person, including detention, are uses of the same cessation/prevention verb.'),
'disolver':('Separar las partículas o moléculas','The exact dissolution reading is the physical version of a single lexical verb, dissolution of social unions is later extension of separation.'),
'distribuir':('Dividir algo entre varias personas','Apportioning goods, placements and market distribution are domain instances of the same assigning action, not lexical homographs.'),
'diversidad':('Variedad, desemejanza, diferencia','Difference and abundance of different things are abstract quality versus collective result of the same nominal root.'),
'enumeración':('Expresión sucesiva de las partes de que consta un todo','Enumerating parts, count, and rhetorical enumerations all share the action of enumerating within one article.'),
'espectacular':('Que tiene caracteres propios de espectáculo público','Public-show relation and ostentation are literal and transferred uses of the same head.'),
'espectáculo':('Función o diversión pública celebrada en un teatro','Public performance and figurative public scandal are forms of that which attracts and draws an audience, not independent spelling strata.'),
'estabilidad':('Cualidad de estable','The stable quality (archive) and physical equilibrium are the same quality used specifically.'),
'estatus':('Posición que una persona ocupa en la sociedad','Social standing is the human case of the same relative-position noun.'),
'existencialista':('Perteneciente o relativo al existencialismo','Adjective and adherent substantivation in one head; archival and CORPES POS are exact and retained.'),
'facilitar':('Hacer fácil o posible la ejecución de algo','Providing the means and making easy are avowed ordinary senses of the same facilitation verb.'),
'heterogeneidad':('Cualidad de heterogéneo','Varied composition is the manifestation of the heterogeneous quality, as explicitly linked by adjacent editorial definitions.'),
'hábitat':('Lugar de condiciones apropiadas para que viva un organismo','Organism’s living conditions and later human living environment are extensions of a single head; the archival biology slot is independently positive.'),
'impaciente':('Que no tiene paciencia','Desiring or awaiting anxiously characterizes the lack of patience in the same head.'),
'impureza':('Materia que, en una sustancia, deteriora','Contaminant vs property of being impure (including transferred moral quality) are metonymic senses under one noun.'),
'indignación':('Enojo, ira o enfado vehemente','English edition separates outrage/anger/disgust renderings; DLE one lexical sense confirms they are not competing headwords.'),
'inventario':('Asiento de los bienes','Ordered list and its physical record refer to the same act/result; the editorial document definition explicitly links back to 1a.'),
'irrisión':('Burla con que se provoca a risa','The deriding mockery and object of mockery are directly linked by the second entry’s reference to 1a.'),
'liberar':('Hacer que alguien o algo quede libre','Freeing captive, obligation, constraint or substance are applications of same release event, preserving exact scope.'),
'predicción':('Acción y efecto de predecir','Act of predicting versus words predicted are the same act/result nominal branch.'),
'progresivo':('Que avanza o aumenta gradualmente','Archive going forward and progressing are two complementary paraphrases under the same adjective.'),
'proponer':('Manifestar con razones algo para conocimiento','Proposing an idea and proposing a candidate are uses of the same introducing verb; exact general proposal is separate from semantic sub-types only.'),
'provocador':('Que provoca, incita, estimula o excita','The person prone to seek conflicts is a specialization of the same provoking adjective.'),
'requisito':('Circunstancia o condición necesaria para algo','English edition splits near-synonym renderings; original Spanish exact head gives a single necessary-condition meaning.'),
'unanimidad':('Cualidad de unánime','Agreement in opinion/vote and the related adverbial phrase express the single quality of being unanimous.'),
}
m.ANCHORS={w:v[0] for w,v in LINKS.items()}
base=m.verify_editor
def verify_editor(path,w,code):
    t=base(path,w,code)
    if t:
        t['exact_editorial_branch']['same_lexical_head_reason']=LINKS[w][1]
    return t
def select(d):
    r={}
    for w,x in d.items():
        if w not in LINKS:continue
        dct=x['dictionary_hits']
        if len(dct)!=2 or {d['edition'] for d in dct}!={'es','en'}:continue
        if not any(len(d['exact_slots'])>1 for d in dct):continue
        if m.n(x['archived_reading'] or '') not in {m.n(g) for k in next(y for y in dct if y['edition']=='es')['exact_slots'] for g in k['gloss']}:continue
        r[w]=x
    return r
m.verify_editor=verify_editor;m.strict=select
if __name__=='__main__':m.run(*map(Path,sys.argv[1:]))
