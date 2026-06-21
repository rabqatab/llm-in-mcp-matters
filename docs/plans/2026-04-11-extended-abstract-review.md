# Extended Abstract Revision Review

**Paper:** "Same Agent, Different Discovery: Why Client Model Identity Matters"
**Venue:** AgentSearch Workshop @ SIGIR 2026 (2-page extended abstract, excl. references)
**Deadline:** April 15, 2026 (AoE)
**Review date:** 2026-04-11

---

## Part A — Critical Issues (Must Fix Before Submission)

These issues will cause desk rejection or serious reviewer penalties.

### A1. Template boilerplate not cleaned up

The file still contains the ACM sample template defaults that must be replaced or removed:

| Line(s) | Problem | Fix |
|----------|---------|-----|
| 59-62 | `\setcopyright{acmlicensed}`, `\copyrightyear{2018}`, `\acmYear{2018}`, `\acmDOI{XXXXXXX.XXXXXXX}` | For a non-archival workshop: remove or set to workshop values. Safest: `\settopmatter{printacmref=false}` and suppress these. |
| 64-66 | `\acmConference[Conference acronym 'XX]{Make sure to enter the correct conference title...}{June 03--05, 2018}{Woodstock, NY}` | Replace with AgentSearch @ SIGIR 2026 info, or suppress entirely for workshop submission. |
| 73 | `\acmISBN{978-1-4503-XXXX-X/2018/06}` | Remove or blank out. |
| 217 | `\renewcommand{\shortauthors}{Trovato et al.}` | Change to actual short author list (e.g., `Cho and Park, et al.`), or remove to use the default. |
| 236-263 | CCS codes are all `"Do Not Use This Code, Generate the Correct Terms for Your Paper"` | Generate real CCS codes at https://dl.acm.org/ccs or remove the block entirely for a workshop submission. |
| 268-269 | Keywords: `Do, Not, Use, This, Code, Put, the, Correct, Terms, for, Your, Paper` | Replace with real keywords (e.g., `Model Context Protocol, agent discovery, tool selection, LLM evaluation`). |
| 274-276 | `\received{20 February 2007}`, `\received[revised]{12 March 2009}`, `\received[accepted]{5 June 2009}` | Remove these lines entirely. |

**Impact:** Reviewers will see "Woodstock, NY" in the header and placeholder CCS codes. This signals a rushed, unfinished submission.

### A2. Anonymity compliance for double-blind review

The CFP specifies `anonymous=true` (double-blind). The `\documentclass` correctly has `anonymous=true`, which will suppress author names in the PDF. However:

1. **LexLink citation (main.bib:62-67):** The entry cites `https://github.com/rabqatab/LexLink-ko-mcp` with author "Anonymous." The GitHub URL is publicly traceable to the authors. For double-blind, this URL must be anonymized (e.g., replaced with "Anonymous repository, URL withheld for review") or pointed to an anonymous mirror.

2. **Self-citation framing:** The paper says "Using LexLink [cite], an MCP server for Korean legal information" — this is fine if truly third-party, but given the GitHub URL points to the authors, this is effectively a self-citation that identifies them.

**Recommendation:** Replace the LexLink bib entry with:
```bibtex
@misc{lexlink2025,
  author       = {{Anonymous}},
  title        = {{LexLink}: A Korean Legal Information {MCP} Server},
  year         = {2025},
  note         = {Anonymous repository. URL withheld for review. v1.5.2 used for experiments.}
}
```

### A3. Page limit compliance

The PDF currently renders to 2 content pages + 1 references page. This is **compliant** with the 2-page limit (excluding references). However, the un-suppressed ACM metadata (conference header, CCS block, keywords, received dates) consumes vertical space. Once these are cleaned up, the text may reflow and either gain or lose space. **Verify page count after fixing A1.**

---

## Part B — Substantive Issues (Should Fix to Strengthen the Paper)

These address reviewer concerns about scientific rigor and argumentation.

### B1. "Behavioral gap" claim needs qualification (Finding 1, line 428-432)

**Current claim:** "The gap is behavioral, not a capability limitation."

**Problem:** The `no_search` diagnostic shows models *can* use embedded data when search is unavailable, but this doesn't rule out **rational preference** as an alternative explanation. A model might:
- Prefer search because it provides richer/confirmed results
- Have been RLHF-trained to prefer verifiable tool calls over instruction data
- View search as more reliable than static instruction content

The diagnostic proves capability, not that the gap is irrational. The framing overstates the conclusion.

**Suggested revision:** Soften to something like: "The gap reflects a behavioral preference triggered by tool availability, rather than a capability limitation — models demonstrably possess the ability to use embedded data but default to search when available." Add one sentence acknowledging the rational-preference alternative: "Whether this preference reflects a trained bias or a rational strategy (e.g., preferring verifiable sources) remains an open question."

### B2. Provider-level divergence lacks statistical backing (Finding 2, line 434-438)

**Current claim:** Behavior is "structured by provider family and persists across generations."

**Problem:** The evidence is purely descriptive (all Claude → lookup; 4/6 Gemini → search; GPT → 5/9 split). No statistical test of within-family vs. between-family variance. The GPT "split" (5/9 vs. 4/9) actually *undermines* the family-level claim for that provider.

**Suggested revision:** Either:
- Add a sentence acknowledging the GPT exception: "The pattern is strongest for Claude (9/9 consistent) and Gemini (4/6 consistent), while GPT models show greater within-family variance (5/9 search, 4/9 resource), suggesting provider-level tendencies rather than deterministic family behavior."
- Or, if space permits, report a simple statistical measure (e.g., Cramér's V for the association between provider and fallback strategy in R_ne).

### B3. "Regression" framing is too strong (Finding 1, line 432)

**Current text:** "newer models regress within tiers"

**Problem:** "Regression" implies a causal decline. What's actually shown is that EMBED rate is uncorrelated with model recency — a weaker but still interesting claim. The comparison also isn't tier-controlled (GPT-4.1 and GPT-5 may have different architectures, training data, RLHF procedures).

**Suggested revision:** "model recency does not predict EMBED rate — later models can score lower than their predecessors" or "EMBED rate is non-monotonic across model generations."

### B4. Factorial analysis reports no formal statistics (Finding 3, line 440-444)

**Current text:** Reports main effects (+19.9 pp, +19.8 pp) and interaction effects descriptively.

**Problem:** For a 2^3 factorial design, the standard analysis is ANOVA with main effects and interaction terms. The paper reports only descriptive percentages. With n=250 per cell and binary outcomes, formal tests are feasible. The claim that "B dominates for GPT-5-nano (+80.9 pp)" is a per-model observation, not a main effect across models.

**Suggested revision:** Given the 2-page limit, formal ANOVA may not fit. But the language should be more precise:
- Distinguish between "main effect averaged across all models" and "per-model effect"
- The current "+19.9 and +19.8 pp" — clarify: averaged across all 24 models? Across the 9 non-ceiling models? This matters enormously.
- Consider adding a footnote: "Main effects computed as the marginal mean difference across all 24 models; per-model interaction effects are reported descriptively due to space constraints."

### B5. Link to agent ranking systems is underspecified (Section 4, line 449-452)

**Current claim:** "Agent search systems should incorporate client model identity as a first-class ranking signal."

**Problem:** The paper identifies a real problem but doesn't sketch how an agent ranking system would operationalize this. No existing agent search system is cited or described. The connection to agent ranking is the paper's main workshop-relevance argument, but it remains aspirational.

**Suggested revision:** Add one concrete sentence, e.g.: "In practice, this could take the form of client-conditioned ranking functions that weight an agent's capability scores by the consuming model's empirical discovery profile, or dual-indexing schemes that maintain separate capability inventories per client family." Even a brief sketch would significantly strengthen the workshop fit.

### B6. Single-domain generalizability (Section 2, line 309-310)

**Current acknowledgment:** "though results derive from a single domain" (line 310).

**Problem:** The task is narrowly defined — "use a cached ID vs. call search." This is essentially a binary instruction-following test. Reviewers will press on whether the provider-level patterns hold for:
- More complex instruction-embedded data (decision trees, conditional logic)
- Different domains (weather, finance, code)
- Multi-step workflows rather than single-call shortcuts

**Suggested revision:** The current acknowledgment is adequate for a 2-page abstract, but consider strengthening it in §4: "Our findings derive from a single domain with binary ground truth; future work should validate whether provider-level divergence generalizes to multi-step workflows and richer instruction formats."

### B7. Design guideline (i) — "no negative effect" claim (line 456)

**Current text:** "always include few-shot examples (factor C) in server instructions — this is the only modification with no negative effect for any model in our study"

**Problem:** Table 1(a) shows GPT-5-mini goes from 0% (base) to 0% (C alone). Factor C has *no effect*, not *no negative effect*. These are different: "no negative effect" is technically true (0% → 0% is not a decrease), but claiming C is universally beneficial is misleading when it produces 0% for some models.

**Suggested revision:** "this is the only modification that never decreases EMBED rate for any model, though its positive effect varies substantially (0 pp for gpt-5-mini to +95.6 pp for gpt-5.2)."

---

## Part C — Minor / Formatting Issues

### C1. Unused bibliography entries

5 entries in main.bib are never cited in main.tex:

| Bib key | Entry |
|---------|-------|
| `patil2023gorilla` | Gorilla: Large language model connected with massive APIs |
| `li2023apibank` | API-Bank: A comprehensive benchmark for tool-augmented LLMs |
| `zhou2023ifeval` | Instruction-Following Evaluation for Large Language Models |
| `qu20qu2025toolsurvey25tool` | Tool learning with large language models: A survey |
| `wallace2024hierarchy` | The Instruction Hierarchy: Training LLMs to Prioritize... |

These should be removed to keep the bib clean. Note that `qu20qu2025toolsurvey25tool` also has a corrupted key name (likely copy-paste error from `qu2025toolsurvey`).

### C2. BibTeX entry quality

- **`blankenstein2026biasbusters`** (line 146): Changed from `@inproceedings` (ICLR 2026) in the previous version to `@article` (arXiv preprint). If this was accepted at ICLR 2026, use the proceedings version — it's a stronger citation.
- **`schick2024toolformer`** (line 9): Lists `year={2023}` but the bib key says `2024`. The NeurIPS publication was 2023. Standardize.
- **`qin2024toolllm`** (line 18): Missing `year` field in the `@inproceedings` entry (only has it in the key name).
- **`mcpbench2025`** and **`mcpuniverse2025`**: Both list venue as "Workshop on Scaling Environments for Agents" but no year field.

### C3. Table placement

The table uses `[!b]` (bottom of page). Given the two-page constraint, verify this doesn't push content to a third page or leave awkward whitespace. The previous version used `[t]` (top). Test both and choose whichever preserves the 2-page layout best.

### C4. Spacing hacks (lines 122-135)

The `\@startsection` redefinition reduces vertical spacing around `\section` and `\paragraph`. This is common but:
- Verify it doesn't violate ACM template formatting requirements
- Check that the result looks acceptable in the PDF (no text crashing into section headers)

### C5. `\usepackage{kotex}` compatibility

Korean text support via `kotex` requires XeLaTeX or LuaLaTeX. If the workshop uses a LaTeX-based review system (e.g., OpenReview, EasyChair with auto-compilation), verify compatibility. The Korean text only appears in inline examples (민법, 형법, etc.), which are short and shouldn't cause issues, but test with pdfLaTeX as a fallback.

### C6. The `†` grouping (Table 1)

Four Claude models (cl-sonnet-4, cl-sonnet-4.5, cl-haiku-4.5, cl-opus-4.5) produce identical results across ALL conditions and are grouped into one row. This is surprising — these span different capability tiers (haiku vs. sonnet vs. opus) and release dates (2025-05 to 2025-11). A brief explanation would pre-empt reviewer confusion. Possible addition to the caption or a footnote: "These four models produced bit-identical verdict distributions across all 12 conditions, suggesting shared instruction-processing behavior despite different capability tiers."

---

## Part D — Prioritized Revision Action Plan

### Priority 1: Template cleanup (A1) — ~15 minutes
- [ ] Suppress ACM metadata: add `\settopmatter{printacmref=false}`, remove or blank `\acmConference`, `\acmDOI`, `\acmISBN`, `\copyrightyear`, `\acmYear`
- [ ] Remove `\received{...}` lines (274-276)
- [ ] Replace or remove CCS block (236-263) and keywords (268-269)
- [ ] Fix `\shortauthors` (217)
- [ ] Remove copyright footer: `\renewcommand\footnotetextcopyrightpermission[1]{}`
- [ ] Recompile and verify page count

### Priority 2: Anonymity fix (A2) — ~5 minutes
- [ ] Anonymize the LexLink bib entry (remove GitHub URL)
- [ ] Verify no other identifying information leaks

### Priority 3: Clean bibliography (C1, C2) — ~10 minutes
- [ ] Remove 5 unused bib entries
- [ ] Fix `blankenstein2026biasbusters` venue (arXiv → ICLR 2026 if accepted)
- [ ] Fix `schick2024toolformer` year inconsistency
- [ ] Add missing `year` to `qin2024toolllm`, `mcpbench2025`, `mcpuniverse2025`

### Priority 4: Soften overclaimed findings (B1, B3, B7) — ~20 minutes
- [ ] B1: Qualify "behavioral gap" — acknowledge rational-preference alternative
- [ ] B3: Change "regress" to "non-monotonic" or similar
- [ ] B7: Clarify "no negative effect" vs. "no effect" distinction
- [ ] B2: Add qualifier for GPT family split undermining family-level claim

### Priority 5: Strengthen workshop relevance (B5) — ~10 minutes
- [ ] Add one sentence sketching how client-aware ranking could work mechanistically
- [ ] Strengthen the single-domain limitation discussion (B6)

### Priority 6: Verify and polish (C3-C6) — ~15 minutes
- [ ] Test table placement [!b] vs [t] — verify 2-page layout
- [ ] Verify kotex compatibility with submission system
- [ ] Add brief explanation for the † identical-model grouping
- [ ] Final recompile and visual check

---

## Part E — What NOT to Change

These aspects of the paper are strong and should be preserved:

1. **The diagnostic condition design** — the `no_search` ablation is the paper's strongest contribution. Don't dilute it.
2. **The three-finding structure** — clean, well-delineated, each tied to specific experimental conditions.
3. **The information density** — for a 2-page abstract, the paper packs the right amount. Don't try to add more content.
4. **The four design guidelines** — concrete, actionable, memorable. Guideline (i) about few-shot examples is the standout.
5. **Table 1** — despite being dense, it's comprehensive and well-organized. The dual (a)/(b) layout works.
6. **The title** — "Same Agent, Different Discovery" is punchy and accurately captures the finding.
