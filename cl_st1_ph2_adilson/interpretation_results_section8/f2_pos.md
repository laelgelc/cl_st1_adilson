## f2, positive pole: **Participant-focused exchange**

The positive pole tentatively reflects **making speakers and addressees explicit while exchanging, comparing or correcting information about them**. The strongest evidence is the cluster of overt personal pronouns, particularly first- and second-person subjects. In Spanish, where a subject pronoun can often be left unexpressed, forms such as *yo*, *tú* and *vos* can make it clear whose answer, position or action is at issue. Negation helps speakers mark differences, correct assumptions or refuse proposals; ellipsis lets them respond without repeating material supplied by a previous turn. Neither negation nor ellipsis is required. This is an interpretation of the factor pole, not yet an established dimension label.

### Supporting features

| Status | Code | Feature | Loading |
|---|---|---|---:|
| Primary | v110 | Personal pronouns in subject position (*pronombres personales en posición de sujeto*) | +0.646 |
| Primary | v010 | Stressed personal pronouns (*pronombres personales tónicos*) | +0.596 |
| Primary | v111 | First-person subject pronouns (*pronombres de primera persona en posición de sujeto*) | +0.523 |
| Primary | v112 | Second-person subject pronouns (*pronombres de segunda persona en posición de sujeto*) | +0.448 |
| Primary | v069 | Adverbs of negation (*adverbios de negación*) | +0.361 |
| Primary | v148 | Negative adverb *no* (*adverbio de negación no*) | +0.356 |
| Secondary | v141 | Indicative mood (*modo indicativo*) | +0.365 |
| Secondary | v167 | Ellipsis of other constituents (*elipsis de otros constituyentes*) | +0.356 |
| Secondary | v092 | Ellipsis (*elipsis*) | +0.341 |
| Secondary | v049 | Present tense (*presente*) | +0.326 |

The pronoun features carry the most weight, but they are not four independent signals: one subject *yo* can count towards v010, v110 and v111. Likewise, *no* can count towards both negation features, whereas *tampoco* illustrates the broader v069 category. The two ellipsis tags also frequently coincide. Ellipsis supports a reading based on turns that draw on one another; the indicative and present are compatible with asking and stating things about participants, but are less specific to that function. The supplied primary and secondary classifications are retained even where the loadings are similar.

### Evidence in context

- **didactic_1.** In `ESP_EM_L029_D009.txt` (+48.68), *«Yo, 17. ¿Y vos? Yo, 16»* makes the change of respondent explicit while leaving the predicate recoverable from *«¿Cuántos años tenés?»*. The tags mark the pronouns for person and subject status and also mark ellipsis. There is no negation, despite this being the highest-scoring supplied excerpt. In `ESP_CL_L059_D012.txt` (+48.47), *«Yo también»* and *«pues yo no»* use the same overt subject form to express alignment and contrast with the stated preference. Here the tags place ellipsis on the response particles and code *no* under both v069 and v148.
- **didactic_2.** In `ESP_CL_L067_D003.txt` (+39.57), *«Yo soy Raúl»*, *«¿Y tú?»* and *«Yo Mijail»* foreground participants in a name exchange without disagreement. *«Me llamo Catherine»* also shows that the first person need not be expressed by an overt subject pronoun, even within this short exchange. In `ESP_FE_L029_D019.txt` (+29.88), *«¿Y tú?»* and *«No, yo no»* bring together participant reference, negation and recoverable material. The tags mark *hiciste* and *jugué* as indicative but not present: the exchange concerns yesterday, so present tense is not essential to the interpretation.
- **Spontaneous.** In `CON_ES_C003_D689.txt` (+44.01), *«Tú estuviste …, ¿no?»* is answered by *«No, no no, no estuve»*. The overt *tú* identifies whose presence is being checked, but the correction has no overt *yo*. The tags distinguish confirmation-seeking *¿no?* from the negative response. In `CON_ES_C005_D074.txt` (+23.96), *«yo no fumo»* and *«yo tampoco»* show that negation can express alignment as well as opposition, and the latter is tagged for general negation and ellipsis but not for *no*. In `CON_ES_C003_D264.txt` (+21.03), *«Vas tú»* and *«Que vas tú»* show participant focus used to assign a turn, not just to exchange personal information.
- **Ambiguous spontaneous evidence.** In `CON_ES_C003_D340.txt` (+30.21), the alternation between *«yo tengo tres»* and *«Tú tienes tres»* is clear, but the final *no* in *«o sea que es que, no»* is harder to interpret. The negation and ellipsis tags do not establish whether it is a complete rejection, a self-correction or part of an abandoned turn. Tag treatment also varies: the confirmation tag in *«Luego, luego hay que partirlo, ¿no?»* in `CON_ES_C003_D414.txt` (+16.52) receives v069 and v148 as well as a tag-question annotation, unlike *¿no?* in `CON_ES_C003_D689.txt`.

### Relative subcorpus means

| Subcorpus | Mean f2 score | Documents |
|---|---:|---:|
| spontaneous | +1.448 | 1,953 |
| didactic_1 | −1.448 | 1,953 |
| didactic_2 | −1.628 | 1,953 |

Spontaneous has the highest mean, followed by didactic_1 and then didactic_2. The model was fitted to spontaneous and didactic_1; didactic_2 was subsequently projected onto those same factors. These are descriptive differences in relative scores, not evidence of significance, causation or uniform subcorpus behaviour. The high positive scores of the selected didactic excerpts illustrate that a negative group mean does not preclude strong positive scores for individual documents.

### Limitations and researcher review

The most secure reading is **explicit reference to conversational participants**. The broader account of what speakers do with that reference is less certain: reciprocal questions, disagreement, self-positioning and turn allocation can all yield the pattern. “Disagreement” is too narrow, while “spontaneity” would confuse the subcorpus ordering with a communicative function. The opposite pole’s common nouns, prepositions and definite articles suggest a possible contrast with more noun-centred phrasing, but do not independently establish the positive pole’s function.

Before adopting a dimension label, review how the annotation handles detached or elliptical forms such as *¿Y tú?*, and distinguish clause negation, standalone responses, confirmation tags and restarts. It would also be useful to check whether the interpretation holds after accounting for overlapping feature counts, document length, repeated dialogue templates and clustering by source conversation. The excerpts were selected by relative score order and illustrate possible readings rather than their prevalence. Zero is not an absolute linguistic threshold.
