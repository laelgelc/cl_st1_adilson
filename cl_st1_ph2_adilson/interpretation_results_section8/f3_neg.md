## 1. Tentative label and interpretation

**f3 negative: “Low infinitival–modal profile”** is a provisional, contrastive label, not a communicative-function label. No features load negatively in the supplied table, so there is no co-occurring feature set from which to infer a distinct function for this pole. Lower scores place texts away from the positive cluster of infinitival, modal and lexical-verb features; they do not tell us what speakers are doing instead.

Several low-scoring excerpts use finite clauses or verbless turns to identify people and things, exchange routine information or manage social contact. Those are plausible explanations for why *particular excerpts* make little use of the positive-pole constructions, not evidence that identification, description or social contact defines the negative pole.

## 2. Loading evidence

There are **no primary or secondary loadings on the negative pole** in the supplied table. The following are **all primary positive loadings**, listed only to establish the contrast. No secondary loadings are supplied for either pole.

| Code | Feature name | Positive loading |
|---|---|---:|
| v087 | *oraciones de infinitivo* (infinitival clauses) | +0.833 |
| v138 | *formas verbales de infinitivo* (infinitive verb forms) | +0.783 |
| v196 | *infinitivo regido por verbo modal o semimodal* (infinitives governed by a modal or semi-modal verb) | +0.759 |
| v048 | *verbos modales perifrásticos* (periphrastic modal verbs) | +0.737 |
| v132 | *modales de posibilidad* (possibility modals) | +0.536 |
| v133 | *modales de obligación* (obligation modals) | +0.464 |
| v038 | *verbos léxicos* (lexical verbs) | +0.442 |
| v124 | *verbos de acción o actividad* (action or activity verbs) | +0.348 |

The four largest loadings make infinitival constructions and their association with modality the main basis for the label. Possibility and obligation specify parts of that modal profile; lexical and action/activity verbs have smaller, but still primary, loadings. Several categories can count aspects of the same construction, so the cluster should not be read as eight independent signals. In particular, lower scores do not imply the absence of action, possibility or obligation as meanings.

## 3. What the excerpts show

| Subcorpus and identifier | Reading in context and annotation |
|---|---|
| **didactic_1 — `ESP_CL_L003_D003.txt` (−7.71)** | The speakers evaluate a painting, identify it as a Picasso and check the artist’s connection to *Guernica*. The tagged version repeatedly marks finite *es* with `{40, 49, 141}`; the original shows how those forms support identification and attribution without an overt infinitival construction. |
| **didactic_1 — `ESP_CL_L003_D011.txt` (−7.71)** | *Seguro que hay un problema* expresses epistemic certainty, while *está muy preocupado* and *estás especialmente antipático* evaluate states or behaviour. The annotation marks *Seguro* with `{146}` and *hay* with `{46, 49, 90, 141}`. In context this *hay* is existential, not the obligation construction *hay que* plus infinitive. The excerpt is not devoid of stance simply because it lacks that positive-pole construction. |
| **didactic_2 — `ESP_CL_L004_D004.txt` (−7.71)** | Repeated *es* and *son*, tagged with `{40, 49, 141}`, identify buildings and describe their age, style and surroundings. This relatively extended exchange shows that the low-scoring examples are not all brief greetings or fragments. |
| **didactic_2 — `ESP_CL_L010_D013.txt` (−7.71)** | *¿La Puerta del sol? — Todo recto* is readily read as a request for and provision of directions. The answer has no overt verb and is tagged *Todo* `{72, 905, 917}` and *recto* `{66, 905, …}`. It nevertheless guides action, which argues against calling the pole ‘non-action-oriented’. |
| **spontaneous — `CON_ES_C002_D391.txt` (−7.71)** | *Hola*, *qué tal, cómo estás* and *bien, bien, todo tranquilo* perform a check-in. The tags mark finite *estás* with `{40, 49, 141}` and mark the second *bien* with `{103}` for repetition. This illustrates social contact at a low score, but not a function shared by all low scorers. |
| **spontaneous — `CON_ES_C002_D050.txt` (−7.38)** | The speakers describe and evaluate family members. The tag `{38}` on *crecido* in *han crecido* records a lexical verb in a participial construction. Its presence is compatible with a low factor score: a lower score is not a requirement that every positively loading feature be absent. |
| **spontaneous — `CON_ES_C003_D724.txt` (−7.28)** | Counting, rather than greeting or description, dominates the excerpt, and the numerals carry `{8.1}`. *Hablando* carries `{38}` and `{139}`, but occurs in a parenthetical transcription note, not a speaker’s turn. This is a case for checking whether non-dialogue material entered the counts. |

The originals establish what the turns do in context; the tagged versions show how the same material was analysed, not independent confirmation. For example, *Mira* introduces a person in both `ESP_CL_L011_D008.txt` (**didactic_1**) and `ESP_CL_L019_D017.txt` (**didactic_2**), both at −7.71, but only the latter token receives `{56.1, 904}` in addition to the discourse-related tags. That is a coding distinction to review, not evidence of a communicative difference between the two turns.

## 4. Relative subcorpus means

| Subcorpus | Mean f3 score | Documents | Role |
|---|---:|---:|---|
| didactic_2 | +0.373 | 1,953 | Projected onto the fitted factors |
| didactic_1 | +0.270 | 1,953 | Used to fit the model |
| spontaneous | −0.270 | 1,953 | Used to fit the model |

On the same factor scale, **spontaneous has the lowest mean**, **didactic_1 is higher**, and **didactic_2 is highest**. This is a descriptive ordering, not evidence of significance, causation or a shared purpose within any subcorpus. In particular, the −7.71 excerpts in both didactic groups show why positive group means should not be read as uniform document behaviour. All the excerpts supplied here have negative scores, but they were selected by relative score order; zero is not an absolute linguistic threshold.

## 5. Limitations and researcher review

The clearest alternative to a communicative interpretation is that **different kinds of dialogue reach the low end through relatively little use of the same positive-pole constructions**. Finite description, routine greetings, elliptical directions and counting can all produce that contrast without sharing a function. Segmentation, excerpt length and the treatment of fragments or transcription notes are also worth checking, rather than assuming they account for the scores.

Researcher review should check the full loading table and its reporting threshold; inspect document-level feature counts and score distributions, including the repeated reported value of −7.71; audit ambiguous verb forms and non-speech material; and verify that the projected subcorpus used the fitted model’s preprocessing and scaling. Unless that review establishes a coherent negative feature set, **retain the contrastive label and leave the negative pole without a distinct communicative function**. It is a factor pole, not yet an interpreted dimension pole.
