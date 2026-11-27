# Writing Signatures

A style guide for decisive, didactic non-fiction. Part 1 lists patterns that make text read as machine-written. Part 2 lists the patterns to use in their place, drawn from my own published writing (Possantti & Marques, 2023, *REGA* 20, e20).

# Part 1: Signatures to Avoid

Tiers rank how strongly each pattern signals AI on its own. S and A tier items should be removed outright; B and C tier items become a problem when they accumulate.

---

## S tier: instant giveaway

### Negation pivot
Setting up a position nobody holds so the real claim lands as a revelation.
- Avoid: "This isn't just a tool; it's a new way of thinking." / "It's not about speed, it's about trust."
- Do: State the claim directly. "The tool changes how the team plans releases."

### Em-dash dependence
Em dashes used for asides, punchlines, and as general-purpose glue.
- Avoid: "The results were clear — the model had failed."
- Do: Use a comma, colon, period, or parentheses. Allow at most one em dash per page, and only where nothing else works.

### House vocabulary
- Avoid: *delve, tapestry, testament to, navigate the complexities, ever-evolving landscape, in the realm of, multifaceted, rich history, plays a pivotal role.*
- Do: Use the plain word, or cut the phrase.

### Sycophantic bookends
- Avoid: "Great question!", "You're absolutely right!", "I hope this helps!", "Let me know if you'd like me to…"
- Do: Start with the content and stop when it's finished.

---

## A tier: very strong signal

### Leaked scaffolding
Constraints from the brief or prompt that end up stated in the text, even though the reader never saw the brief.
- Avoid: "Values are computed from the raw series, never interpolated." (when nobody would assume interpolation) / "Here's a concise, jargon-free summary." / "Without relying on external libraries, the script…" / "Accessibility was a key consideration throughout."
- Do: Let the rule shape the work and keep it out of the text. Mention it only if the reader would otherwise assume the wrong thing. Test: delete the "never Y" clause; if nothing is lost, it was scaffolding.
- Legitimate use: "Discharge was estimated from the rating curve, not measured directly." This carries information.

### Reflexive rule of three
- Avoid: "Clear, concise, and compelling." Every list has exactly three rhythmically matched items.
- Do: List as many items as actually exist. Two is fine. Four is fine.

### Dramatic micro-fragments
- Avoid: A long sentence followed by "And that changes everything." / "That's the point." / "Full stop."
- Do: Fold the point into the sentence, or trust the reader to notice it.

### Colon and question reveals
- Avoid: "The result? A 40% speedup." / "Here's the thing:" / "The catch:"
- Do: "The change made the pipeline 40% faster."

### False inclusivity
- Avoid: "Whether you're a beginner or a seasoned pro…"
- Do: Write for the actual reader.

### Bolded-label bullets everywhere
- Avoid: Breaking prose into **Label:** fragment lists, followed by a "Key takeaways" section.
- Do: Write paragraphs when the ideas connect. Use lists only for items that are actually parallel.

### Wrap-up paragraph
- Avoid: "Ultimately…", "At the end of the day…", "In summary…" followed by a restatement.
- Do: End on the last substantive point.

---

## B tier: suspicious in combination

| Pattern | Avoid | Prefer |
|---|---|---|
| Verb and adjective inflation | leverage, foster, empower, underscore, streamline, unlock, elevate, robust, seamless, crucial, vital, nuanced | use, support, show, simplify, strong, smooth, important, or nothing |
| Signposting | "Let's dive in." / "Let's break it down." | Start the explanation |
| Hedge stacking | "It's worth noting that this can potentially help" | "This helps" (or one precise hedge) |
| Unearned profundity | "quietly reshaping", "something deeper", "the data tells a story" | Say what the data shows |
| Personified abstractions | "the figure teaches", "the code speaks for itself" | Name the actual actor |
| "Not only… but also" as a default frame | "It not only reduces cost but also improves quality" | "It reduces cost and improves quality" |
| Decorative formatting | Emoji bullets, Title Case Headings, bold scattered through prose | Plain headings, bold only for terms being defined |

---

## C tier: weak signal, matters in volume

- **Forced balance:** "On one hand… on the other" when one side is clearly stronger. Say which side is stronger.
- **Synonym cycling:** "the model… the system… the framework…" for the same thing. Pick one term and repeat it.
- **Metronomic rhythm:** every paragraph the same length, every section the same shape. Vary the structure to fit the content.
- **"Imagine…" openers** and invented second-person scenarios.
- **Scare quotes for emphasis:** "you can't just 'make it pretty.'" Remove them or name what you mean.

---

## D tier: not a problem on its own

Semicolons, the Oxford comma, sentences starting with "However," passive voice where the actor doesn't matter, an occasional "crucial," clear structure. Careful human writers use all of these. Don't strip them out to sound less like AI.

---

# Part 2: Signatures to Use

The target voice is decisive and didactic: the text takes positions, explains them, and teaches the reader enough to check them. Examples are translated from a technical note on four principles for mapping watershed restoration priority areas with hydrological models.

### 1. Claim-first paragraphs (the skim test)
Open every paragraph with its claim. The rest of the paragraph explains, supports, and qualifies it. Reading only the first sentence of each paragraph should reconstruct the whole argument.
- Example: "The second principle is to consider the influence of topography on surface runoff generation mechanisms." The paragraph then gives the reason, the evidence, and the mechanism.
- Typography: in reports and long documents, the lead sentence can be set in bold. This differs from the A-tier bolded-label bullet because it is a complete sentence making a claim, and a paragraph follows it.
- Weak opening: "In the case of Figure 1c, the PLANS model simulation showed that the hydrological anomaly was distributed heterogeneously." The finding is buried behind the pointer. Stronger: "The hydrological anomaly was distributed heterogeneously across the landscape (Figure 1c)."

### 2. Declared framework, held constant
Announce the structure early, number it, and repeat it in the same words in the abstract, introduction, section openings, and conclusion. Give every section the same internal order: claim, reason, literature, result from the case study.
- Example: the four principles appear with identical numbering in the abstract, the introduction, the four section openings ("The first principle is…", "The second principle is…"), and the conclusion.

### 3. Name a concept once, then never rename it
Coin or adopt a term, define it at first use, and reuse it verbatim. This is the opposite of synonym cycling.
- Example: "This difference, which is an additionality potential, is called the hydrological anomaly." After that, the text says "hydrological anomaly" every time.

### 4. Inline glosses
Translate a technical term where it appears, with "that is" or "in other words".
- Example: "the equifinality problem (Beven, 2006), that is, the difficulty of empirical justification from point-based, incomplete information".

### 5. Abstract claim, then a concrete case
Follow a general statement with a specific scenario the reader can picture.
- Example: "For example, with models we can deduce what would happen to river flow if a rural watershed were urbanized or, conversely, reforested."

### 6. Teach by contrast, and end with a verdict
Explain a concept against its counterpart (Dunnean vs. Hortonian runoff, SWAT vs. InVEST, operational vs. tactical and strategic scales). Then say which one serves the problem. This differs from C-tier forced balance because the comparison ends in a position.
- Example: Dunnean and Hortonian mechanisms are defined side by side, followed by the verdict that the growing use of SWAT in the literature captures only the Hortonian one.

### 7. Decisive verdicts
State conclusions plainly when the evidence supports them. Hedge only where the uncertainty is real, and say where it lies.
- Example: "Simplified or purely data-driven models are not applicable to this type of problem." / "This point, however, has been largely ignored by the literature."
- Weak verdict: "TOPMODEL is an interesting alternative." "Interesting" hedges a claim the paragraph then supports firmly. Say what it is suited for.

### 8. Explain why a gap exists
Don't stop at "the literature lacks X". Give the cause.
- Example: the literature works at tactical and strategic scales, and "this is due to the intrinsic structure of the hydrological models used", semi-distributed models that aggregate results by sub-basin.

### 9. Concede, then commit
Acknowledge what the alternative gets right, then state why the position still holds.
- Example: "Although rewarding passive preservation has its merits (…), the expected return on investment from the downstream beneficiaries' perspective justifies the pursuit of additionality."
- Boundary with the S-tier negation pivot: "This seems obvious, but it is not" works here because practitioners actually hold the "obvious" view, and the next clause gives the mechanism (programs can end up rewarding inaction). Use this move at most once per text.

### 10. Every general claim lands in the case study
Each principle is followed in the same section by a concrete result. Evidence is not deferred to a later section.
- Example: "The results in the Arroio Castelhano basin show that…"

### 11. Figures carry the argument
Reference panels precisely (Figure 2b-i). Write captions that stand alone. A caption title can be a claim.
- Example: "Figure 5 – Uncertainty is information."

### 12. Distill a section into an operational rule
End a section with a rule the reader can apply. This differs from the A-tier wrap-up paragraph because it adds something usable instead of restating.
- Example: "the priority lots are, ultimately, those with high anomaly and low uncertainty."

### 13. Fence the scope explicitly
Close by stating what the work does not cover. Unlike leaked scaffolding, scope limits are information the reader needs to judge where the results apply.
- Example: "this proposal is strictly limited to the use of hydrological models in the planning phase of watershed restoration programs."

### Dash budget
Spaced en dashes or em dashes are acceptable where they introduce a consequence ("decisions become more robust – the priority lots are…"). The reference paper uses about three in six pages. Keep to roughly one per section. The S-tier rule targets density, not existence.

---

## Final pass checklist

1. **Skim test:** read only the first sentence of each paragraph. The argument should hold. Rewrite any opening that is a pointer, a transition, or setup.
2. **Term check:** each key concept uses the same word throughout.
3. **Contrast check:** every comparison ends with a verdict.
4. Search for `—` and `–`. Keep about one per section, each introducing a consequence.
5. Search for "not", "never", "isn't", "rather than" and check each for a negation pivot or leaked scaffolding.
6. Count three-item lists. If most lists have three items, cut or expand some.
7. Read the first and last sentences of the whole text. Delete any that only greet, praise, summarize, or offer more help.
8. Read aloud. Rewrite any sentence that sounds like a slogan.
