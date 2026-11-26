# Experiment 01: landing headline

Status: design only. Implemented in Step 5.

## Question
Does a shorter, benefit-first headline make more visitors pick a vibe?

## Hypothesis
Variant B will raise the share of landing visitors who pick a vibe, because it states the benefit in the first words.

## Variants (50/50)
- **A (control):** "Tell it the weather and the plan. It builds the outfit from clothes you already own. Start by picking a vibe: it only changes the colours."
- **B:** Short, benefit-first line, exact wording to be written and frozen before launch (e.g. "Get today's outfit from clothes you already own."). Only this text changes.

## Metrics
- **Primary:** share of exposed visitors who fire `select_content` (vibe picked).
- **Guardrail:** share of exposed visitors who later fire `rating_submitted` (the key event). B must not lower it.
- Unit: visitor (anonymous random ID), not page view.

## Population
Visitors who accepted analytics. Others always see A and nothing is stored. So results describe consenting visitors only and may differ from everyone.

## Sample size
Formula per variant, alpha 0.05 two-sided, power 0.8:
n = (z(1-a/2)·sqrt(2·p̄·q̄) + z(power)·sqrt(p1·q1 + p2·q2))² / (p2 - p1)²

| Baseline | Target | n per variant |
|---|---|---|
| 50% | 60% | 388 |
| 40% | 50% | 388 |
| 30% | 40% | 356 |
| 20% | 25% | 1,094 |
| 5% | 6% | 8,158 |

The baseline is unknown. Step 1: run the app a week with tracking and no test to measure it. Minimum detectable effect to plan for: +10 percentage points. A small hobby app may only get a few hundred visitors, so a smaller effect cannot be detected: say so in the write-up rather than overreading a noisy result.

## Run rules
- Run length fixed in advance: at least 14 days (covers two weekends) and until n per variant is reached. Write the end date down at launch.
- No peeking: do not stop early because a result looks good.
- Analyse once at the end: two-proportion z-test plus confidence interval for the difference.
- Sample ratio check: chi-square test of the actual split against 50/50. If it fails (p < 0.01), the test is broken; fix before reading results.
- One test at a time. No changes to the page during the run.

## Decision
Ship B only if the primary metric improves with a confidence interval above zero and the guardrail is not worse. Otherwise keep A. An inconclusive result is a valid outcome.
