# §4 Implications — Polished Version

**목적**: §4 Implications에 (a) 교수님 요청에 따른 **concrete findings를 prose style로** 추가, (b) **protocol-level recommendation**을 central claim으로 elevate. 기존 3-paragraph 구조와 prose style을 최대한 유지.

**작성일**: 2026-04-14
**적용 대상**: `assets/paper/extended-abstract/main.tex`의 `\section{Implications for Agent Design}` 블록 전체
**Base version**: 현재 `main.tex` (user's most recent edit; L486--L491 영역)
**선택된 옵션**: 3-B (2개 구현안: pre-injection + consult-first callback) + 4-A (기존 assessment 유지 + `"More fundamentally"` 접속어로 protocol recommendation 추가)

---

## 교수님 피드백 매핑

| 교수님 요청 | Polished 버전에서 반영된 위치 |
|---|---|
| `"어떠한 것들을 발견했다 하는 내용이 좀 더 나타나면 좋겠다"` | Paragraph 1에 `"Concretely,"`로 이어지는 3개 findings prose가 추가됨 |
| `"서버 인스트럭션을 따르는 것을 기본적으로 따를수있게 mcp 프로토콜에서 지원을 해야한다"` | Paragraph 2에 `"More fundamentally, MCP hosts need an explicit mechanism..."` 추가됨 |
| `"명시적으로 서버 인스트럭션을 먼저 따르도록 하는 장치가 호스트 내에 필요하다"` | 교수님 원문의 `"명시적으로 먼저 따르도록 하는 장치"`를 `"an explicit mechanism that places server instructions first in the client LLM's deliberation order"`로 영역화 |
| `"프롬프트에 들어가는 토큰도 아낄 수 있고"` | `"Either approach eliminates the need for per-server prompt engineering and reduces prompt-token overhead"` |

---

## 적용 방법

`main.tex`의 `\section{Implications for Agent Design}` 부터 해당 섹션의 마지막 `\end{document}` 직전 구분선(`% ============`)까지 전체를 **아래 polished 버전으로 교체**.

---

## Polished §4 LaTeX

```latex
\section{Implications for Agent Design}

The same data routed through different MCP channels produces 
0--100\% utilization variance driven by client LLM behavior, not 
MCP server design. Concretely, the \texttt{no\_s} diagnostic proves 
23/24~models can consume instruction-embedded data at 
$\phi \geq 99\%$, yet 9~models fall below 15\% once a search tool 
is merely available at baseline; Claude models maintain near-100\% 
compliance while GPT-5 and Gemini~3-Pro drop below 2\%; and 
instruction-level interventions (BCD reaches $\phi \geq 86\%$ for 
20/24~models) can still backfire on individual model families 
(GPT-5.2: $5\% \to 0\%$ under B alone), leaving neither provider 
family nor model recency as a reliable predictor of consumption.

Capability assessments of MCP servers should therefore be 
client-conditioned---reported per client LLM, or aggregated via 
per-family capability profiles---since an agent's effective 
capability set depends on how it exposes data and on which client 
LLM consumes it. More fundamentally, MCP hosts need an explicit 
mechanism that places server instructions first in the client 
LLM's deliberation order---either by pre-injecting 
\texttt{instructions} as a system-priority directive that client 
LLMs are trained to obey, or by enforcing a 
consult-instructions-first callback before each tool-selection 
step. Either approach eliminates the need for per-server prompt 
engineering and reduces prompt-token overhead.

For server developers: (i)~always include few-shot examples---the 
only factor that never decreases $\phi$; (ii)~combine B+C+D 
($\geq$86\% for 20/24~models); (iii)~validate with floor-tier 
models; (iv)~prefer instruction-level over resource-as-tool 
interventions.
```

---

## 변경 사항 상세 (paragraph by paragraph)

### Paragraph 1 — Headline + Findings (prose 확장)

**기존**:
> *The same data routed through different MCP channels produces 0--100\% utilization variance driven by client LLM behavior, not MCP server design; neither provider nor model recency predicts consumption.*

**Polished**:
> *The same data routed through different MCP channels produces 0--100\% utilization variance driven by client LLM behavior, not MCP server design. **Concretely**, the \texttt{no\_s} diagnostic proves 23/24~models can consume instruction-embedded data at $\phi \geq 99\%$, yet 9~models fall below 15\% once a search tool is merely available at baseline; Claude models maintain near-100\% compliance while GPT-5 and Gemini~3-Pro drop below 2\%; and instruction-level interventions (BCD reaches $\phi \geq 86\%$ for 20/24~models) can still backfire on individual model families (GPT-5.2: $5\% \to 0\%$ under B alone), leaving neither provider family nor model recency as a reliable predictor of consumption.*

**변경 요약**:
- 기존 첫 문장(topic sentence) **그대로 유지**
- 기존 후반 절(`"neither provider nor model recency predicts consumption"`)은 **살려서 마지막 절로 이동**
- 중간에 `"Concretely,"`로 시작하는 **한 긴 문장**을 삽입하여 3개 findings를 prose로 열거
- Findings는 semicolon(;) 3개로 구분:
  1. **Finding 1 (behavioral bypass)**: `"23/24 models can consume... at $\phi \geq 99\%$, yet 9 models fall below 15%"`
  2. **Finding 2 (provider divergence)**: `"Claude models maintain near-100\% compliance while GPT-5 and Gemini 3-Pro drop below 2\%"`
  3. **Finding 3 (factorial + backfire)**: `"BCD reaches $\phi \geq 86\%$ for 20/24 models... can still backfire on individual model families (GPT-5.2: 5%→0% under B alone)"`

**이유**: User 지시 `"enumeration 없이 prose style 유지"`를 만족. 번호 매김 bold list 대신 semicolon-separated clauses로 findings를 열거. 기존 문장의 head와 tail은 고스란히 유지되어 현재 structure와 maximum compatibility.

**단어 증가**: +75 단어 (기존 ~30 → polished ~105)

### Paragraph 2 — Assessment + Protocol Recommendation (기존 유지 + 추가)

**기존**:
> *Capability assessments of MCP servers should therefore be client-conditioned---reported per client LLM, or aggregated via per-family capability profiles---since an agent's effective capability set depends on how it exposes data and on which client LLM consumes it.*

**Polished**:
> *Capability assessments of MCP servers should therefore be client-conditioned---reported per client LLM, or aggregated via per-family capability profiles---since an agent's effective capability set depends on how it exposes data and on which client LLM consumes it. **More fundamentally**, MCP hosts need an explicit mechanism that places server instructions first in the client LLM's deliberation order---either by pre-injecting \texttt{instructions} as a system-priority directive that client LLMs are trained to obey, or by enforcing a consult-instructions-first callback before each tool-selection step. Either approach eliminates the need for per-server prompt engineering and reduces prompt-token overhead.*

**변경 요약**:
- **기존 assessment 문장 100% 그대로 유지**
- `"More fundamentally,"` 접속어로 이어지는 **2개 새 문장** 추가:
  - **첫 번째 새 문장**: Protocol-level recommendation의 core claim + 2개 구체 구현안 (pre-injection + consult-first callback)
  - **두 번째 새 문장**: 두 접근의 benefit (토큰 절감 + prompt engineering 불필요)

**이유**: User가 선택한 옵션 4-A (`"More fundamentally"`로 protocol recommendation을 상위 claim으로 승격하되 기존 assessment 문장은 유지`). 기존 문장이 "operational workaround"이고 새 문장이 "structural fix"인 관계로, 두 claim이 서로 다른 층위에서 공존 가능.

**구체 구현안 2개 선택 근거** (옵션 3-B):
- **(a) Pre-injection as system-priority directive**: training-level 접근. LLM이 system-priority 채널의 instructions를 `"trained to obey"`한다는 가정. Anthropic이 Claude를 이렇게 학습시킨 것이 이 접근의 proof-of-concept
- **(b) Consult-first callback**: host-level 접근. Provider의 training 협력 없이 host 구현만으로 가능. 가장 actionable한 구현안

교수님 원문 `"명시적으로 서버 인스트럭션을 먼저 따르도록 하는 장치"`의 영역화: `"an explicit mechanism that places server instructions first in the client LLM's deliberation order"`.

**단어 증가**: +65 단어 (기존 ~45 → polished ~110)

### Paragraph 3 — Server Developer Guidelines (변화 없음)

**기존 = Polished**:
> *For server developers: (i)~always include few-shot examples---the only factor that never decreases $\phi$; (ii)~combine B+C+D ($\geq$86\% for 20/24~models); (iii)~validate with floor-tier models; (iv)~prefer instruction-level over resource-as-tool interventions.*

**변경 요약**: 없음. User 지시 `"현재에 최대한 맞춰주면 좋겠다"`를 존중하여 4개 guidelines 그대로 유지.

**고려한 변경사항 (적용 안 함)**: `"For server developers under the current protocol:"`로 `"under the current protocol"` 추가 가능 — 이렇게 하면 Paragraph 3이 `"interim mitigations"`임이 명시적으로 드러나서 Paragraph 2의 `"More fundamentally"`와 호응. 하지만 user 지시를 존중하여 기존 문장 변경 없이 유지.

**단어 증가**: +0 단어 (기존 ~45 그대로)

---

## 전체 분량 변화

| Paragraph | 기존 단어 수 | Polished 단어 수 | Δ |
|---|---|---|---|
| P1 (Headline + findings) | ~30 | ~105 | +75 |
| P2 (Assessment + Protocol) | ~45 | ~110 | +65 |
| P3 (Guidelines) | ~45 | ~45 | 0 |
| **§4 합계** | **~120** | **~260** | **+140** |

§4는 약 **2.2배 확장**. 한 컬럼 기준 약 **8~10줄 추가**.

---

## 분량 budget 분석

### 현재 상태
- §2 polished 미적용 (별도 document로 대기 중): +110 단어 여력
- §4 polished 적용 시: +140 단어
- **총 증가분** (두 polish 모두 적용 시): **+250 단어**

### 2-page budget 위협도

1. `\settopmatter{printacmref=false}` 적용으로 확보된 공간: 약 6~8줄
2. §4 +140 단어: 약 8~10줄 추가 필요
3. §2 polished 추가 시 더 늘어남

**예상 결과**: §4만 단독 적용 시 2-page 경계선. §2 polished까지 같이 적용하면 2.5-page로 over할 가능성 높음.

### 대응 방안 3가지

**옵션 bgt-A**: §4만 우선 적용, §2 polished는 대기
- §4가 교수님의 직접 요청이므로 우선순위 높음
- §2 polished는 차후에 추가 적용 검토

**옵션 bgt-B**: §2 polished + §4 polished 모두 적용 + Table 1 축소
- Table 1의 가장 긴 세로 라인을 압축 (예: factorial 8개 컬럼을 4개로 축소)
- 10~15줄 공간 확보

**옵션 bgt-C**: §2 polished + §4 polished 모두 적용 + references `\footnotesize`
- References 섹션 전체를 작은 폰트로 압축
- 5~8줄 공간 확보

**내 추천**: **옵션 bgt-A**. §4만 먼저 적용해서 컴파일 후 페이지 수 확인하고, §2 polished는 추가 여유가 있을 때 적용.

---

## 검증 체크리스트

적용 후 아래 grep으로 검증:

```bash
# 1. "Concretely," 삽입 확인
grep -n "Concretely, the" assets/paper/extended-abstract/main.tex
# → Paragraph 1에 한 줄 hit

# 2. "More fundamentally" 접속어 확인
grep -n "More fundamentally" assets/paper/extended-abstract/main.tex
# → Paragraph 2에 한 줄 hit

# 3. Protocol recommendation 핵심 구문 확인
grep -n "server instructions first in the client LLM" assets/paper/extended-abstract/main.tex
# → Paragraph 2에 한 줄 hit

# 4. 두 구현안 모두 포함 확인
grep -n "pre-injecting" assets/paper/extended-abstract/main.tex
grep -n "consult-instructions-first" assets/paper/extended-abstract/main.tex
# → 각각 한 줄 hit

# 5. 기존 assessment 문장 유지 확인
grep -n "Capability assessments of MCP servers" assets/paper/extended-abstract/main.tex
# → 한 줄 hit (그대로 유지됨)

# 6. 기존 4-guideline 유지 확인
grep -n "always include few-shot examples" assets/paper/extended-abstract/main.tex
# → 한 줄 hit (변화 없음)
```

6개 grep 모두 hit해야 정상 적용된 것.

---

## 적용하지 않는 부분 (의도적으로 유지)

1. **Paragraph 1의 topic sentence**: `"The same data routed through different MCP channels produces 0--100\% utilization variance..."` — 100% 유지
2. **Paragraph 1의 tail clause**: `"leaving neither provider family nor model recency as a reliable predictor of consumption"` — 기존 `"neither provider nor model recency predicts consumption"`을 살짝 개선하여 유지
3. **Paragraph 2의 기존 assessment 문장**: 100% 유지
4. **Paragraph 3의 4개 guidelines**: 100% 유지, 서두의 `"For server developers:"`도 그대로

---

## 다음 단계

1. 이 문서 review 후 `main.tex`에 polished §4 적용
2. 적용 후 `latexmk` 실행하여 페이지 수 확인 (2-page fit 여부)
3. Page overflow 시 → 옵션 bgt-B 또는 bgt-C로 space 확보
4. Page fit 시 → §2 polished도 이어서 적용 검토
5. 최종 컴파일 후 `Overfull \hbox` 경고 점검
