# OpenReview form: AI4Research @ AAAI 2027 (draft entries)

- **Venue:** The 2nd Workshop on AI for Scientific Research (AI4Research), AAAI 2027, Montréal. Website: https://ai4research-workshop.github.io/
- **Form:** https://openreview.net/group?id=AAAI.org/2027/Workshop/AI4Research
- **Deadline:** **December 10, 2026, 23:59 AoE**, which is Dec 11, 11:59 UTC (Dec 11, 03:59 Pacific). OpenReview closes the form 30 minutes later.
- **Format:**
  - Full papers are 4–7 pages and short papers up to 4 pages, excluding references and appendices.
  - Use the AAAI-27 author kit.
  - Review is double-blind.
  - The workshop is non-archival.
- **Reviewing duty:** the first author must review three other submissions; failing to do so may lead to desk rejection.
- **Form fields:** title, authors, keywords, TL;DR, abstract, PDF, email sharing, data release; license CC BY 4.0. There is no supplementary-material field.

**Nothing has been submitted.** Author names are kept out of this tracked file during review.

## Title

Repair Without Regression? How Prior Experiments Shape AI-Proposed Robot Repairs

## Keywords

AI-assisted experimentation, AI research assistants, case study, evidence standards, reproducibility, replication, pre-registration, regression testing, test prioritization, robot controller repair, Isaac Sim

## TL;DR

Shown records of past robot-repair experiments, AI models mostly copied the best past fix. On a fresh pre-registered panel this repaired more failures, but every proposed repair still broke 3–7 previously solved scenes, mostly hidden by net gains.

(247 characters; limit 250.)

## Abstract

AI research assistants increasingly propose fixes to failed experiments after reading records of earlier attempts. We measure what such a record does in a setting where every outcome is exactly attributable: repairing a simulated Franka pick-and-place controller through six bounded parameters. Four language models proposed repairs with and without a table of 50 earlier edits. History-informed answers fixed more target scenes and broke fewer solved ones, but five of eight copied one earlier edit, so we froze the seven resulting configurations and rescored them on a fresh, pre-registered 120-scene panel. Out of sample, history answers again repaired more target scenes (+7.3 per answer, 95% CI [4.6, 10.0]) and lost fewer old successes (3.3 against 5.1), but the loss difference missed its pre-registered criterion (−1.9 [−5.1, 1.4]). A second pre-registered round of 48 answers showed the same pattern (target +5.5 [3.4, 7.8]; losses −1.8 [−4.6, 1.0]) but added only four new configurations: with the record, two thirds of answers copied the best earlier edit; without it, over half repeated the two first repairs. A zero-cost rule, adopting the earlier edit with the most target successes and then fewest losses, tied for best on both counts. All 11 AI configurations broke 3–7 previously solved scenes, although nine raised net old success; rerunning the unchanged controller in another scene order lost 1 old success. In a separate pre-registered test, old scenes ranked by past losses detected new regressions in 14 of 20 edits, against 36% for random retests. Prior records steer both proposals and retesting, and aggregate scores hide the regressions.

(1664 characters; limit 5000.)

## PDF

`submission/AI4Research2027_submission_anonymous.pdf` (copy of `paper/main_ai4r.pdf`)
