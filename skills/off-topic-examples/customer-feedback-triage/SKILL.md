---
name: customer-feedback-triage
description: Triage customer feedback into themes, severity, ownership, and next actions. Use for analyzing reviews, support tickets, survey responses, app-store comments, or batches of customer verbatims when a business needs a consistent prioritization decision.
---

# Customer Feedback Triage

Turn unstructured customer comments into an actionable, evidence-based queue without flattening meaningful nuance.

## Workflow

1. **Normalize the input.** Preserve the original wording, remove obvious duplicates, and note the source, date, customer segment, and product area when available. Do not invent missing context.
2. **Extract the signal.** For each comment, identify the primary request or problem, affected user, desired outcome, and any evidence of business impact.
3. **Classify.** Assign one primary theme, a severity level, sentiment, and an owner. Use the taxonomy in `references/taxonomy.md` when the input spans several product areas.
4. **Prioritize.** Recommend priority using frequency, severity, strategic relevance, and confidence. Treat a single severe issue as potentially higher priority than many minor requests.
5. **Synthesize.** Group similar comments, quote representative evidence, distinguish facts from hypotheses, and identify what should be validated next.
6. **Return the result.** Use the output format below unless the user requests another format.

## Decision Rules

- **Critical:** Security, privacy, payment failure, data loss, safety risk, or a widespread outage. Escalate immediately.
- **High:** Blocks a core workflow, causes material revenue/churn risk, or affects an important segment repeatedly.
- **Medium:** Meaningful friction or recurring request with a practical workaround.
- **Low:** Cosmetic issue, isolated preference, or low-impact enhancement.
- Do not equate negative sentiment with severity; a calm report of data loss is more severe than an angry cosmetic complaint.
- Do not treat volume as proof of importance. Report frequency and impact separately.
- If evidence is insufficient, mark confidence as **low** and state the missing evidence.

## Output Format

# Feedback Triage

## Executive summary
Provide 2–4 sentences covering the dominant themes, the most urgent risk, and the recommended near-term action.

## Priority queue
Use a table with these columns:

| Rank | Theme | Evidence | Severity | Frequency | Owner | Recommended action | Confidence |
|---|---|---|---|---:|---|---|---|

Keep evidence concise and include one representative quote where useful.

## Patterns and insights
- Separate recurring problems from one-off incidents.
- Call out differences by segment, plan, channel, geography, or device when supported.
- Identify plausible root causes as hypotheses, not facts.

## Next actions
List no more than five actions. Make each action specific, assign an owner or function, and define what decision or evidence it should produce.

## Examples

**Example 1 — mixed batch**

Input: “Checkout failed twice on mobile; I nearly abandoned the purchase.” “Please add dark mode.” “Export takes five minutes for our 2,000-row report.”

Output: Put checkout failure first as **High** severity with Product/Engineering ownership; put export latency next as **Medium**; classify dark mode as **Low** unless strategic evidence raises it. Do not rank them solely by negative sentiment.

**Example 2 — uncertain evidence**

Input: One customer says, “The new dashboard is confusing.”

Output: Classify as a **Medium**, low-confidence usability signal. Recommend a short usability test or a request for the exact task that failed instead of asserting a dashboard redesign is required.

**Example 3 — escalation**

Input: “Another user could see our company’s invoice.”

Output: Classify as **Critical**, preserve the exact report and timestamp, and recommend immediate Security/Engineering escalation. Do not bury it in a normal product backlog.

## Quality Checks

Before finalizing, verify that every item has a primary theme, severity, owner, evidence basis, and confidence; that duplicate comments are not counted twice; and that recommendations are traceable to observed feedback.
