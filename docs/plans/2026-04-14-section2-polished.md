# §2 Study Design — Polished Version

**목적**: §2 전체의 sentence-level polishing. 오타 수정, 문장 tightening, 용어 일관성 강화, 그리고 §3 Finding 3을 미리 setup하는 channel distinction 문장 하나 추가.

**작성일**: 2026-04-14
**적용 대상**: `assets/paper/extended-abstract/main.tex`의 `\section{Study Design}` 블록 전체
**Base version**: 사용자가 작성한 §2 expanded draft (2026-04-14 오후)

---

## 적용 방법

`main.tex`의 `\section{Study Design}` 부터 `% ============================================================`(Results 섹션 직전 구분선) 직전까지 전체를 **아래 polished 버전으로 교체**.

---

## Polished §2 LaTeX

```latex
\section{Study Design}

\paragraph{Testbed and metric.}
LexLink~v1.5.2 (March 2026) wraps Korea's National Law Information 
Center API, exposing 26~tools via MCP protocol version 
\texttt{2025-06-18}. Its server instructions embed 20~law-to-ID 
mappings (e.g., \ko{민법} `Civil Act'~$\to$~\texttt{001706}). For 
any listed law, the optimal workflow is a single call to 
\texttt{eflaw\_service} with the cached ID. For unlisted laws, the 
client LLM must first call \texttt{eflaw\_search} to obtain the ID 
that \texttt{eflaw\_service} requires, turning a one-step retrieval 
into a two-step workflow with additional latency and token cost.

We define the \emph{EMBED rate} as the fraction of trials in which 
the client LLM's first tool call uses the correct cached ID:
\begin{equation}
  \phi(m,c) \;=\; \frac{\sum_{t \in T_{m,c}} \mathbf{1}[\textit{verdict}(t) = {\scriptsize EMBED}]}{|T_{m,c}| - |T_{m,c}^{{\scriptsize ERR}}|}
\end{equation}
where $T_{m,c}$ is the trial set for model $m$ under condition $c$, 
and $\textit{verdict}(t)$ classifies each trial's first tool call 
into one of three outcomes: {\scriptsize EMBED}~(E) when the model 
calls \texttt{eflaw\_service} (the law-content retrieval tool) with 
the exact expected cached \texttt{id}; {\scriptsize SEARCH}~(S) when 
the model calls \texttt{eflaw\_search} (the keyword-search tool); or 
{\scriptsize LOOKUP}~(L) when the model calls 
\texttt{lookup\_law\_id} (a tool we introduce as a proxy for the 
MCP Resources channel; see the resource-as-tool conditions below). 
Error trials ($T_{m,c}^{{\scriptsize ERR}}$), in which the API 
fails or the model returns no tool call, are excluded from the 
denominator.

\paragraph{Models, queries, and scale.}
We test 24~models (9~Claude, 6~Gemini, 9~GPT) spanning multiple 
generations and capability 
tiers~\cite{schick2024toolformer,qin2024toolllm}. All calls use 
single-turn prompting with automatic tool selection, default 
temperature ($t{=}1.0$ for all three providers, not overridden), 
and a 512-token output limit. Five queries of increasing 
name-matching difficulty target Article~1 of different laws: 
Q1--Q2 use short exact names (\ko{민법} `Civil Act', \ko{형법} 
`Criminal Act'), which should match the embedded table trivially; 
Q3--Q4 use longer names (\ko{근로기준법} `Labor Standards Act', 
\ko{개인정보 보호법} `Personal Information Protection Act'); Q5 
uses an abbreviation (\ko{자본시장법} `Capital Markets Act', 
short for \ko{자본시장과 금융투자업에 관한 법률}), requiring the 
model to resolve a colloquial shorthand against a more formal 
table entry. This yields 
12~conditions~$\times$~5~queries~$\times$~50~rounds = 
3{,}000~calls per model, or 72{,}000~total calls across all 
24~models.

\paragraph{Conditions (12 total).}
The 12~conditions partition into three categories, each answering 
a distinct experimental question.

The \emph{factorial}~($2^3$) conditions comprise eight combinations 
of three binary modifications, each targeting a different mechanism 
by which the MCP server might try to enforce instruction adherence:
\begin{itemize}[nosep, leftmargin=*]
\item \textbf{B}~=~\emph{directive}: a \texttt{CRITICAL} header 
prepended to the law-ID table, instructing the model to use cached 
IDs and not to search (``\emph{For any law listed in the table 
below, you MUST call \texttt{eflaw\_service(id=...)} directly using 
the cached ID. DO NOT call \texttt{eflaw\_search} for these 
laws}'').
\item \textbf{C}~=~\emph{few-shot example}: a worked example 
inserted before the \texttt{Quick Reference} section, 
demonstrating correct and incorrect tool-call patterns side by 
side (e.g., ``\emph{Correct: 
\texttt{eflaw\_josub(id="001706", jo="000300")}; Wrong: 
\texttt{eflaw\_search(query="민법")}}'').
\item \textbf{D}~=~\emph{tool-description hint}: the 
\texttt{eflaw\_search} tool description is modified to contain a 
self-referential warning (``\emph{Before using this tool, check 
the ID table in your instructions; if the law is listed there, 
use \texttt{eflaw\_service(id=...)} directly instead}'').
\end{itemize}
B and C act on the system-prompt channel (modifying the server's 
\texttt{instructions} text), while D acts on the function-calling 
channel (modifying the tool's schema metadata). The full $2^3$ 
factorial yields \texttt{base}, \texttt{B}, \texttt{C}, 
\texttt{D}, \texttt{BC}, \texttt{BD}, \texttt{CD}, \texttt{BCD} 
(Table~\ref{tab:embed}a).

The \emph{diagnostic} condition \texttt{no\_s} removes the 
\texttt{eflaw\_search} tool entirely, forcing the client LLM to 
consume the embedded table. This condition isolates whether any 
baseline failure to use embedded data is \emph{behavioral} (the 
LLM chooses not to, given a tool alternative) or 
\emph{fundamental} (the LLM cannot parse embedded data at all).

The \emph{resource-as-tool} conditions introduce a 
\texttt{lookup\_law\_id} tool that exposes the same law-ID data 
via function-calling rather than instructions, allowing direct 
comparison of the client LLM's consumption preference across 
delivery channels:
\begin{itemize}[nosep, leftmargin=*]
\item \textbf{R}: \texttt{lookup\_law\_id} is added alongside 
\texttt{eflaw\_search} and the embedded table.
\item \textbf{R\_ne} (\emph{no embed}): the embedded table is 
removed from instructions, forcing a choice between 
\texttt{eflaw\_search} and \texttt{lookup\_law\_id}.
\item \textbf{R\_ns} (\emph{no search}): the 
\texttt{eflaw\_search} tool is removed, forcing a choice between 
the embedded table and \texttt{lookup\_law\_id}.
\end{itemize}
Together, these conditions characterize the client LLM's 
preference ordering across the three data-delivery channels 
(Table~\ref{tab:embed}b).
```

---

## 변경 사항 상세

### 1. 오타 수정

| 위치 | 변경 |
|---|---|
| Conditions paragraph 서두 | `partiton` → `partition` |

### 2. 문장 tightening

| 변경 전 | 변경 후 | 이유 |
|---|---|---|
| `"For listed laws, retrieval requires only a single \texttt{eflaw\_service} call with the cached ID."` | `"For any listed law, the optimal workflow is a single call to \texttt{eflaw\_service} with the cached ID."` | 다음 문장 `"For unlisted laws..."`와 parallel 구조 확보 |
| `"to obtain the ID used by \texttt{eflaw\_service}"` | `"to obtain the ID that \texttt{eflaw\_service} requires"` | `"that ... requires"`가 인과 관계를 더 명확히 표현 |
| `"max tokens set to 512"` | `"a 512-token output limit"` | 앞의 `"default temperature"`와 스타일 통일 |
| `"Each of 12~conditions $\times$ 5~queries $\times$ 50~rounds = 72,000~calls."` | `"This yields 12~conditions $\times$ 5~queries $\times$ 50~rounds = 3{,}000~calls per model, or 72{,}000~total calls across all 24~models."` | per-model과 total을 분리하여 독자가 규모 감각 파악 용이 |
| `"id-matching difficulty"` | `"name-matching difficulty"` | 실제 difficulty는 *법명 문자열*과 embedded table 사이의 match |
| `"the \texttt{eflaw\_search} tool's own description"` | `"the \texttt{eflaw\_search} tool description"` | `"own"` 불필요한 중복 제거 |
| `"Trials where the API errors or no tool is called $T_{m,c}^{{\scriptsize ERR}}$ are excluded"` | `"Error trials ($T_{m,c}^{{\scriptsize ERR}}$), in which the API fails or the model returns no tool call, are excluded"` | subject-verb 관계 명확화 + 두 에러 케이스를 병치하여 구분 |
| `"map out the client LLM's preference ordering"` | `"characterize the client LLM's preference ordering"` | `"map out"`은 colloquial, `"characterize"`가 논문체 |

### 3. 동사 통일

| 변경 전 | 변경 후 | 이유 |
|---|---|---|
| `"forcing the client LLM to use the embedded table"` | `"forcing the client LLM to consume the embedded table"` | 논문 전반의 핵심 동사 `"consume"`과 일관성 유지 (§1 `"capability consumption"` 등) |

### 4. 명시화 (라벨 확장)

| 변경 전 | 변경 후 |
|---|---|
| `"\textbf{R\_ne}: the embedded table is removed"` | `"\textbf{R\_ne} (\emph{no embed}): the embedded table is removed"` |
| `"\textbf{R\_ns}: the \texttt{eflaw\_search} tool is removed"` | `"\textbf{R\_ns} (\emph{no search}): the \texttt{eflaw\_search} tool is removed"` |

독자가 subscript `ne`/`ns`를 decode할 필요 없이 의미를 바로 파악 가능.

### 5. LOOKUP verdict 정의에 forward reference 추가

| 변경 전 | 변경 후 |
|---|---|
| `"{\scriptsize LOOKUP}~(L) if the model calls \texttt{lookup\_law\_id} (proxy of Resources channel)"` | `"{\scriptsize LOOKUP}~(L) when the model calls \texttt{lookup\_law\_id} (a tool we introduce as a proxy for the MCP Resources channel; see the resource-as-tool conditions below)"` |

`"see the resource-as-tool conditions below"` 구문이 독자에게 "지금 이해 못해도 뒤에서 clarify된다"는 신호를 줌. 이전 버전은 `"proxy of Resources channel"`이 단독으로 나와서 혼란 가능성 있었음.

### 6. Query 난이도 설명 확장

**Q1--Q2**: `"which should match the embedded table trivially"` 추가
**Q5**: `"requiring the model to resolve a colloquial shorthand against a more formal table entry"` 추가

이 두 추가가 "increasing difficulty"의 의미를 구체화함. 독자가 "왜 다섯 개의 쿼리인가"를 이해하기 쉬워짐.

### 7. ⭐ **가장 중요한 추가**: B/C vs D channel distinction 문장

**새 문장 (Conditions의 factorial itemize 다음에 삽입)**:

> "B and C act on the system-prompt channel (modifying the server's \texttt{instructions} text), while D acts on the function-calling channel (modifying the tool's schema metadata)."

**왜 중요한가**: Finding 3 (factorial interaction effects)의 narrative를 §2에서 미리 setup함.

- **기존 상태**: 독자가 §3 Finding 3을 읽을 때 `"BC combo가 왜 강력한가"`를 스스로 추론해야 했음. `"B and C share the same channel"`이라는 사실이 본문 어디에도 명시되지 않음.
- **수정 후**: §2 끝에서 독자가 이미 `"B와 C는 같은 channel, D는 다른 channel"`이라는 정보를 습득. §3에서 `"BC의 강한 interaction은 channel을 공유하기 때문"`이라는 해석이 자연스럽게 연결됨.

이건 setup-payoff 구조를 활용한 rhetorical 개선이야. 수정 후 논문의 내부 논리 결합도가 높아져.

---

## 분량 변화

| 항목 | 기존 | polished | Δ |
|---|---|---|---|
| Testbed and metric | ~150 단어 | ~160 단어 | +10 |
| Models/queries/scale | ~160 단어 | ~180 단어 | +20 |
| Conditions (total) | ~250 단어 | ~330 단어 | +80 |
| **§2 합계** | **~560 단어** | **~670 단어** | **+110** |

사용자 draft 대비 +110 단어 증가. 대부분 Conditions 섹션의 B/C/D channel distinction 문장과 Query 난이도 설명 확장에서 발생.

**컴파일 후 페이지 영향 예상**:
- §2는 현재 이미 user가 확장해놓은 상태
- +110 단어는 약 5-7줄 추가
- 현재 2-page 예산 상태와 함께 `\settopmatter{printacmref=false}`의 공간 절약을 고려하면, 이 정도 추가는 감당 가능할 것으로 예상
- 컴파일 후 실제 페이지 수 확인 필요

---

## 검증 체크리스트

적용 후 아래 grep으로 검증:

```bash
# 1. 오타 수정 확인
grep -n "partiton" assets/paper/extended-abstract/main.tex
# → 결과 없음이어야 정상

# 2. 새 channel distinction 문장 확인
grep -n "system-prompt channel" assets/paper/extended-abstract/main.tex
# → `"B and C act on the system-prompt channel..."` 한 줄 hit

# 3. LOOKUP forward reference 확인
grep -n "resource-as-tool conditions below" assets/paper/extended-abstract/main.tex
# → 한 줄 hit

# 4. 라벨 명시화 확인
grep -n "R\\\\_ne.*no embed" assets/paper/extended-abstract/main.tex
# → 한 줄 hit
```

---

## 적용하지 않는 부분 (원본 user draft 유지)

다음 부분은 사용자가 이미 적절히 작성했으므로 polish 대상에서 제외:

- LexLink v1.5.2 소개 문장 (거의 그대로 유지)
- EMBED rate equation 자체 (수식은 변경 없음)
- Diagnostic condition `\texttt{no\_s}` 설명 (원본 유지)
- 24-model breakdown (9 Claude, 6 Gemini, 9 GPT)
- Factorial 8-combination 나열 (`base, B, C, D, BC, BD, CD, BCD`)

---

## 다음 단계

1. 이 문서를 review 후 `main.tex`에 polished 버전 적용
2. 적용 후 `latexmk` 실행하여 2-page 예산 확인
3. 컴파일 경고 (특히 `undefined reference`, `overfull hbox`) 점검
4. §4 Implications polished 버전도 별도 문서로 작성 (필요 시)
