## Tentative label: **Compact interactional coordination**

The negative pole of f4 appears to capture exchanges in which speakers use direct questions and affirmative imperatives to elicit a response or prompt an action, while leaving subjects or other material unexpressed when the wording or the immediate exchange makes them recoverable. The combination is more informative than any feature alone: a question makes a short answer possible, an echo can check what was heard, and a directive can move the exchange on. This is a tentative interpretation of a **factor pole**, not yet an established dimension pole.

## Supporting features

| Status | Code and feature | Loading | Contribution to the interpretation |
|---|---|---:|---|
| Primary | **v166 — subject omission or tacit subject** (*elipsis de sujeto o sujeto tácito*) | −0.454 | The largest negative loading. An understood subject can be left unexpressed, as in *te los has comprado* or *tengo*. This is also routine Spanish grammar, so it does not diagnose interactional coordination on its own. |
| Primary | **v171 — direct interrogatives with an interrogative element** (*interrogativas directas con elemento interrogativo*) | −0.373 | Elicit specific information or initiate clarification, as in *¿De parte de quién?* |
| Primary | **v172 — direct polar interrogatives** (*interrogativas directas polares*) | −0.351 | Invite confirmation or rejection, as in *¿Está Beatriz?*; the same form can also serve as a request. |
| Primary | **v056_1 — affirmative imperative** (*imperativo afirmativo*) | −0.328 | Can prompt action or speech, as in *Pruébatelos* or *Dime*, but also includes conventional openings, apologies and attention-getters. |
| Secondary | **v165 — verbless or elliptical clauses** (*oraciones sin verbo o elípticas*) | −0.374 | Captures reduced units such as *Un momento* or a price given without a verb. |
| Secondary | **v092 — ellipsis** (*elipsis*) | −0.357 | Broadly captures context-dependent forms, notably short answers such as *Sí* and *No*. |
| Secondary | **v167 — ellipsis of other constituents** (*elipsis de otros constituyentes*) | −0.335 | Highlights reduction beyond subject omission, including short answers whose remaining content is supplied by the preceding question. |

The primary and secondary designations are those supplied, not a ranking by loading magnitude. The three secondary features often tag the **same** stretch of text, so they reinforce a reading of compactness without providing three independent observations. As contrast only, the positive pole is dominated by relative-clause features, notably **v084** (+0.739) and **v017** (+0.733). This suggests a contrast between compact exchange and relative-clause elaboration, not between dialogue and non-dialogue.

## Examples in context

- **didactic_1 — `ESP_CL_L075_D025.txt` (−14.87).** *¿Qué?* is a short clarification prompt, *¿Al final te los has comprado?* asks for confirmation, *Sí* answers it, and *Pruébatelos* prompts the next action. The tags place 171 on *Qué*, 172 and 166 on *has*, the three ellipsis codes on *Sí*, and 56.1 and 166 on *Pruébatelos*. The original makes clear why these forms belong together: each turn draws on the previous one. By contrast, *cómo* in *A ver cómo te quedan* is not a separate direct question.
- **didactic_1 — `ESP_CL_L075_D005.txt` (−20.81) and `ESP_EM_L012_D011.txt` (−15.87).** In the first, *¿Está Beatriz? — ¿Beatriz? No…* combines a full polar question, a name echo and a negative response. The echo is tagged both as polar and as elliptical; in context it can be read as checking the name. *¿Diga?* is tagged 56.1 despite its question punctuation and functions as a telephone opening rather than a straightforward command. The second example is strongly negative without a direct question in the excerpt: *¡Mira…!*, *¡Cuidado!* and *Perdone* instead illustrate attention, warning and apology. The pole is therefore not reducible to question–answer sequencing.
- **didactic_2 — `ESP_FE_L030_D017.txt` (−15.92) and `ESP_CL_L103_D001.txt` (−15.41).** The former alternates three polar questions with *Sí / No / Sí*, tagged for overlapping ellipsis categories; it has no affirmative imperative in the excerpt. The latter uses *¿Qué tenés que hacer…?*, *¿No querés venir…?*, *¿llevo algo?* and *Traé el postre* to organise an invitation and what to bring. The tags distinguish the interrogative types and mark the imperative. Here a polar form serves as an invitation or offer, not merely a request for a yes or no.
- **didactic_2 — `ESP_GE_L010_D018.txt` (−41.78).** The original contains direct questions, including questions proposed for a survey, and a fragment answer, *A que me den información oficial*. It also contains extended explanation and elaboration, including *Lo primero que tenemos que preguntar…*, so its very negative score does not imply uniformly short turns. The supplied tagged excerpt, `¿ Time{171}?`, does not align with the original. The text can illustrate the coexistence of questioning and elaboration, but the annotation and the inputs behind this extreme projected score need checking.
- **spontaneous — `CON_ES_C003_D097.txt` (−10.10) and `CON_ES_C002_D265.txt` (−10.80).** In the former, *¿Qué sigue?*, *guarda otra vez*, *¿no?* and *Sí sí* help speakers establish what has happened and what to do next. Repeated *mira* is also tagged as an imperative, but often directs attention rather than requesting a distinct action. In the latter, repeated *qué?* and *qué dijiste?* are clarification bids; the isolated *qué?* receives both interrogative and ellipsis tags. Much of that sequence recurs in `CON_ES_C002_D291.txt` (spontaneous, −10.42), so the two excerpts should not be counted as independent illustrations without checking segmentation.

## Relative subcorpus means

| Subcorpus | Mean f4 score | Documents |
|---|---:|---:|
| didactic_1 | −1.898 | 1,953 |
| didactic_2 | −1.593 | 1,953 |
| spontaneous | +1.898 | 1,953 |

The model was fitted to **didactic_1** and **spontaneous**; **didactic_2** was subsequently projected onto the same factors. On f4, didactic_1 has the most negative mean, didactic_2 is slightly less negative, and spontaneous has a positive mean. This is a descriptive ordering, not evidence of statistical significance, causation or uniform behaviour. The negative-scoring spontaneous excerpts illustrate that the proposed pattern is not confined to the didactic material. Examples were chosen by relative score order: they illustrate possible readings rather than establish prevalence, and zero is not a linguistic boundary.

## Limitations and researcher review

A narrower interpretation is **density of direct prompts and reduced turns**, without assuming that these always serve a single interactional function. The selected telephone routines may concentrate several features in very little text; the extended water discussion shows that compact exchanges can also occur within more elaborated discourse. Before adopting the label, review the factor’s sensitivity to document length and normalisation, recurring scenarios, and overlapping dialogue segments. In the annotation, check how omitted subjects are distinguished from impersonal constructions, how echoes and alternative questions are classified, and whether formulaic *diga*, *oye* and *mira* are coded consistently as imperatives. The misaligned didactic_2 excerpt and the overlap among ellipsis codes merit particular attention. Tags show how the text was coded; they are not independent confirmation of the interpretation.
