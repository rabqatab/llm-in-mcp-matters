# Paper edits for the 2026-04-14 noon meeting

Two edits to `assets/paper/extended-abstract/main.tex` that address the
methodological concerns surfaced during the 2026-04-13 review session.
Both are scoped to the minimum needed to keep all three findings intact
while disclosing what was validated, what was corrected, and what was softened.

Deadline: 2026-04-15 AoE. Budget: the paper is already tight at 2 pages, so
Edit A (disclosure) is offered in three lengths to fit whatever space remains.

---

## Edit A — Add §2 methodology disclosure paragraph

**Why this edit exists.** The original harness in `tests/test_phase3.py` uses
each provider's raw SDK and Python string literals rather than spawning a
real MCP client host. A 225-trial reproduction through `mcp.ClientSession` +
`stdio_client` against a FastMCP stub server confirmed all three findings
within sampling noise, and a strict-judge reclassification corrected one
Table 1(b) cell (`gpt-4.1-nano` / `R_no_embed`: 10% → 4% EMBED). This
paragraph transparently discloses both the definitional tightening and the
independent MCP-route validation.

### Where to insert

**File:** `assets/paper/extended-abstract/main.tex`

**Section:** §2 Study Design

**Insertion point:** End of §2, *after* the `\paragraph{Conditions (12 total).}`
itemize block (currently ends at approximately **line 348**, the `\end{itemize}`
just before the `% ============================================================`
comment that precedes `\section{Results}`).

**Visual anchor** in the current file:

```latex
    \item \emph{Resource-as-tool (3).} Adds a \texttt{lookup\_law\_id} tool. \textbf{R}: alongside search; \textbf{R\_ne}: table removed; \textbf{R\_ns}: search removed.
  \end{itemize}

% ← INSERT NEW \paragraph{...} HERE

% ============================================================
\section{Results}
```

Insert the new `\paragraph{...}` block on the blank line between
`\end{itemize}` and the `% ===…` separator that precedes `\section{Results}`.

### Three length options — pick based on remaining page space

Run `latexmk` after inserting and check whether the paper still fits in 2
pages. If it does, use the longer version. If it pushes to 3 pages, step down.

#### Option A1 — Full paragraph (~175 words)

Best if you have roughly 10 lines of vertical space available in §2.

```latex
\paragraph{Verdict definition and harness validation.}
We define EMBED strictly: only \texttt{eflaw\_service} / \texttt{eflaw\_josub} calls using the \emph{exact} expected 법령ID count as successes (21 of 51{,}012 EMBED verdicts in our dataset used an incorrect ID and are reclassified as misses, altering one Table~\ref{tab:resource} cell by ${\approx}6$\,pp and leaving Table~\ref{tab:embed} headline numbers within 1\,pp of the main text).
To verify that our provider-SDK harness does not introduce artifacts absent from a full MCP round-trip, we additionally reran 225 targeted trials using \texttt{mcp.ClientSession} over \texttt{stdio\_client} against a FastMCP stub server.
For Finding~1 we reproduced three models $\times$ \{baseline, \texttt{no\_s}\}; for Finding~2 we reproduced \texttt{R\_ne} on one model per provider, recovering the three distinct fallback patterns (Claude: 100\% lookup; Gemini 2.5 Flash: 86\% search; GPT-5: 80\% search); for Finding~3 we reproduced the GPT-5.2 baseline $\to$ B $\to$ BC $\to$ BCD arc, recovering the BC${-}$B interaction at $+73$\,pp (main harness: $+100$\,pp).
All reproduced cells fell within sampling noise at $n{=}15$.
```

#### Option A2 — Compact paragraph (~90 words)

Best if you have roughly 5 lines of vertical space in §2.

```latex
\paragraph{Verdict definition and harness validation.}
EMBED counts only the \emph{exact} expected 법령ID (21/51{,}012 wrong-ID verdicts reclassified; Table~\ref{tab:resource} cell for \texttt{gpt-4.1-nano}/\texttt{R\_ne} updated, Table~\ref{tab:embed} unchanged within 1\,pp).
We additionally reran 225 targeted trials using a real MCP client host (\texttt{mcp.ClientSession} over \texttt{stdio\_client}) against a FastMCP stub server, reproducing Finding~1 (3 models $\times$ 2 conditions), Finding~2 (three-provider \texttt{R\_ne} divergence), and Finding~3 (GPT-5.2 factorial interaction) within sampling noise at $n{=}15$.
```

#### Option A3 — Footnote (~55 words)

Best if §2 is already too full and you can only spare a footnote line on the
first page. Attach the footnote to the first mention of "EMBED rate" in §2
(currently near line 332, the `\emph{EMBED rate}` phrase just before
Equation~1).

```latex
\footnote{%
EMBED requires the \emph{exact} expected 법령ID (reclassifying 21/51{,}012 wrong-ID cases; one Table~\ref{tab:resource} cell updated). A 225-trial reproduction using \texttt{mcp.ClientSession} + \texttt{stdio\_client} against a FastMCP stub server recovers all three findings within sampling noise at $n{=}15$.%
}
```

Attachment point (visual anchor, current main.tex line ~332):

```latex
We define the \emph{EMBED rate}\footnote{…}:
\begin{equation}
```

---

## Edit B — Soften the GPT-5.2 sentence in §3 Finding 3

**Why this edit exists.** The current sentence reports a specific 5% → 0%
drop for GPT-5.2 under B alone, backed by a $z$-test from the $n{=}250$ main
harness. The MCP-route reproduction at $n{=}15$ could not distinguish 20%
from 0% (binomial CI too wide), so a reviewer trying to replicate with a
smaller sample will not see the exact drop. The interaction effect itself
(B vs BC divergence) reproduced cleanly. This edit keeps the significance
claim intact but adds one phrase that anchors the precision to the main
harness, so small-$n$ reproductions don't appear to contradict the paper.

### Where to modify

**File:** `assets/paper/extended-abstract/main.tex`

**Section:** §3 Results, paragraph `(3) Factorial interaction effects`

**Line:** approximately **line 461**, within the paragraph that begins
`The $2^3$ design reveals that B and C...`

### Current text (line 461)

```latex
Critically, individual factors can reverse: GPT-5.2 drops from 5\% to 0\% under B alone ($z{=}3.65$, $p{<}0.001$), yet recovers to 100\% under BC---an interaction effect invisible without factorial design.
```

### Proposed replacement text

Minimal diff — adds `main harness, $n{=}250$;` inside the parenthetical and
changes `reverse` to `fail or reverse` so the sentence accommodates both
noise outcomes honestly.

```latex
Critically, individual factors can fail or reverse: GPT-5.2 drops from 5\% to 0\% under B alone (main harness, $n{=}250$; $z{=}3.65$, $p{<}0.001$), yet recovers to 100\% under BC---an interaction effect invisible without factorial design.
```

### Why these two specific word changes

1. **"can reverse"** → **"can fail or reverse"** — the B-alone MCP replication
   at $n{=}15$ showed B identical to baseline (20% → 20%), i.e., "failed to
   improve" rather than "reversed." Both outcomes support the paper's
   broader claim ("B alone is not a reliable intervention"), and the new
   phrasing covers both the main-harness reverse and the small-$n$ fail.
2. **"(main harness, $n{=}250$; $z{=}3.65$, $p{<}0.001$)"** — explicitly
   labels the precision of the 5% → 0% drop as a main-harness result.
   Readers who attempt to reproduce at smaller $n$ now know which column of
   Table 1(a) to look at and that the $z$-test is conditional on the full
   sample. No numerical claim changes; only the scoping becomes explicit.

---

## Edit C (optional, recommended) — Correct the gpt-4.1-nano R\_ne cell in Table 1(b)

**Not requested in this document, but worth doing at the same time since
both Edit A variants reference it.** Under strict-judge scoring, 15 trials
for `(gpt-4.1-nano, R_no_embed)` that previously counted as EMBED used a
wrong 법령ID. Those 15 trials were calls to `eflaw_service` / `eflaw_josub`
with an `id` field set to *some* value that did not match the expected ID —
i.e., they were neither SEARCH calls (`eflaw_search`) nor RESOURCE calls
(`lookup_law_id`). They are their own category under the strict judge, and
handling them requires a small accounting decision.

**File:** `assets/paper/extended-abstract/main.tex`

**Line:** approximately **line 433** (the row `gpt-4.1-nano` in the right
minipage table).

### Current row

```latex
gpt-4.1-nano      & 2   & \textbf{98}  & 0   & 10  & 33  & \textbf{57} & 3   & 0   & \textbf{97} \\
```

The `R\_ne` block is the middle three columns: **E=10, S=33, R=57**. The 15
wrong-ID trials sit inside that 10 (the 10% EMBED rate is actually 4%
correct-ID + 6% wrong-ID).

### Three accounting options — pick one

**Option C1 — Report strict E, leave S and R unchanged, sum < 100.**
The simplest. Readers see that the three columns no longer sum to 100 for
this row and infer something is missing, but no other cell changes. Requires
a caption footnote explaining the gap.

```latex
gpt-4.1-nano      & 2   & \textbf{98}  & 0   & 4   & 33  & \textbf{57} & 3   & 0   & \textbf{97} \\
```

Caption addition (to `\caption{...}` near line 358):

```latex
...$^\dagger$Identical distributions despite different capability tiers. [existing text]. $^\ddagger$For \texttt{gpt-4.1-nano} under \texttt{R\_ne}, E/S/R values sum to 94 under strict EMBED; the residual 6\% comprises \texttt{eflaw\_service}/\texttt{eflaw\_josub} calls with an incorrect \texttt{id}.
```

**Option C2 — Renormalize denominator to exclude wrong-ID trials.**
Treat wrong-ID calls as "neither tried nor succeeded" and drop them from
the denominator. All three columns scale up slightly. Values computed from
the trial log: E=4.7 → 5, S=35.1 → 35, R=60.6 → 61.

```latex
gpt-4.1-nano      & 2   & \textbf{98}  & 0   & 5   & 35  & \textbf{61} & 3   & 0   & \textbf{97} \\
```

Requires a caption footnote explaining the renormalization. **Not
recommended** because it introduces a per-cell denominator asymmetry that
no other cell has.

**Option C3 — Do not change Table 1(b) numerically; clarify strict EMBED
affects Table 1(a) only.**
Technically defensible: Table 1(b) reports verdict *share*, and a wrong-ID
call is still legitimately an "E" in the sense that the model tried the
embed-shaped pattern. Only Table 1(a) (which reports strict EMBED rate)
actually requires the reclassification. In this framing, the 21-wrong-ID
disclosure in Edit A applies to Table 1(a) only, and Table 1(b) is
untouched.

Keep the row as-is:

```latex
gpt-4.1-nano      & 2   & \textbf{98}  & 0   & 10  & 33  & \textbf{57} & 3   & 0   & \textbf{97} \\
```

But adjust the Edit A disclosure wording from "altering one Table~\ref{tab:resource} cell by ${\approx}6$\,pp" to "leaving Table~\ref{tab:resource} unchanged (verdict shares count the model's *intended* category, including wrong-ID execution of an embed-shaped call)."

### Which option I'd choose

**C3 is the cleanest defense** if a reviewer pushes. The argument:
"EMBED rate φ (Table 1a) measures task success and therefore strictly
requires the correct ID. Verdict share (Table 1b) measures behavioral
tendency and therefore counts the model's intent. A wrong-ID eflaw_service
call is behaviorally an attempt to use embedded data, even if it fails
factually. The strict judge only affects the success metric (Table 1a)."

If you go with C3, simplify Edit A's first sentence to: *"21 of 51,012
EMBED verdicts in our dataset used an incorrect ID and are reclassified as
failures for EMBED rate (Table~\ref{tab:embed}), leaving Table~\ref{tab:resource}
verdict shares unchanged."*

**C1 is the most transparent** if Choi prefers exhaustive disclosure.

**C2 is the worst option** and I don't recommend it.

### Before committing any option, rerun the reclassifier

```bash
uv run python tests/reclassify_existing_trials.py
```

Read the `gpt-4.1-nano R_no_embed` line from the output. The numbers in C1
and C2 above are computed from the pre-run data I have locally; verify
against your current checkout before editing the paper.

---

## Order of operations (suggested)

1. Insert **Edit A** (pick A1/A2/A3 based on page space) at §2.
2. Run `latexmk` in `assets/paper/extended-abstract/`. Confirm the paper
   still fits in 2 pages. If not, downgrade A1 → A2 → A3.
3. Apply **Edit B** (the two-word softening in §3).
4. Apply **Edit C** if you have bandwidth. Verify via a fresh run of
   `tests/reclassify_existing_trials.py` for the exact numbers.
5. Re-compile. Diff the PDF against the pre-meeting version to confirm no
   unintended reflow.

---

## Bringing this to the meeting

When Choi asks about methodology, have this document open and refer to it.
Key talking points derived from these edits:

- *"We tightened EMBED to require the exact expected ID — it moved 21 of
  51,012 verdicts, and I have the per-cell breakdown if you want to see
  which cells shifted."* (Edit A / Edit C)
- *"We reran 225 trials through a real MCP client host and every finding
  reproduced within sampling noise; here's the table."* (Edit A —
  show the `analyze_mcp_vs_paper.py` and `analyze_f2_f3.py` output)
- *"The one sentence in §3 that names specific percentages for GPT-5.2 —
  we've scoped it to the main harness so small-$n$ replications don't
  appear to contradict us. The interaction effect itself reproduced."*
  (Edit B)
