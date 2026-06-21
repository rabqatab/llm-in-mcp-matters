# Terminology 통일 수정 지시서 (Option A)

**목적**: `main.tex` 전체에서 "Agent / Client / LLM / Host / Resource"의 혼재된 용어 사용을 §1 도입부에서 정의한 표준(`MCP servers` / `Host applications` / `client LLM`)에 맞춰 일관되게 통일.

**전제**: §1 도입부(`main.tex:320-326`)에 이미 새 paragraph가 적용되어 `MCP servers`, `Host applications`, `client LLM` 용어가 공식 정의되어 있음.

**작성일**: 2026-04-14

**수정 범위**: 총 8곳 (content-neutral word swaps + 1 sentence addition + 1 case fix). 숫자나 주장은 변경되지 않음. 컴파일 후 2-page 예산 확인 필요.

---

## 수정 #1: Abstract 첫 문장 (`main.tex:242`)

**현재**:
```latex
The Model Context Protocol (MCP) standardizes how agents expose capabilities to LLM, yet whether clients reliably consume those capabilities remains untested.
```

**수정 후**:
```latex
The Model Context Protocol (MCP) standardizes how MCP servers expose capabilities to client LLMs, yet whether these client LLMs reliably consume the exposed capabilities remains untested.
```

**변경 요약**:
- `agents` → `MCP servers`
- `LLM` → `client LLMs`
- `clients` → `these client LLMs`
- `those capabilities` → `the exposed capabilities` (문법 정리)

**이유**: Abstract는 독자가 만나는 첫 문장이고 §1 도입부의 용어 정의를 아직 안 본 시점. MCP 표준 용어로 즉시 정렬해야 혼란이 없음.

**단어 변동**: +4 단어 (17→21)

---

## 수정 #2: Abstract 마지막 문장 (`main.tex:247`)

**현재**:
```latex
These findings demonstrate that client model identity must be a first-class consideration when ranking, recommending, or designing agents.
```

**수정 후**:
```latex
These findings demonstrate that client LLM identity must be a first-class consideration when ranking, recommending, or designing agents.
```

**변경 요약**: `client model identity` → `client LLM identity`

**이유**: `client LLM`이 이미 LLM을 포함하므로 `"client LLM model identity"`는 redundant. `"client LLM identity"`가 깔끔. (다른 곳에서도 이 용어로 통일됨)

**단어 변동**: 0 (단어 교체)

**참고**: 마지막 단어 `"agents"`는 AgentSearch venue convention이므로 유지. 수정 #3에서 `"agent = MCP server"` 등가성을 명시할 예정.

---

## 수정 #3: §1에 AgentSearch convention 명시 (`main.tex:321`)

**현재** (L321 문장):
```latex
We refer to this LLM---which receives the user's query and decides which tools to invoke---as the \emph{client LLM}. Whether the client LLM reliably consumes MCP-exposed capabilities, ...
```

**수정 후** (한 문장 추가):
```latex
We refer to this LLM---which receives the user's query and decides which tools to invoke---as the \emph{client LLM}. Following AgentSearch conventions, we use \emph{agent} interchangeably with \emph{MCP server}. Whether the client LLM reliably consumes MCP-exposed capabilities, ...
```

**변경 요약**: `client LLM` 정의 직후에 `"Following AgentSearch conventions, we use \emph{agent} interchangeably with \emph{MCP server}."` 한 문장 추가.

**이유**: §1 도입부는 `MCP servers`를 공식 용어로 세우지만 본문 나머지(§3, §4, Abstract)는 AgentSearch venue에 맞춰 `agent`를 자주 씀. 독자가 "agent = MCP server"임을 명시적으로 한 번 배우면 모든 후속 혼란이 방지됨.

**단어 변동**: +11 단어

---

## 수정 #4: §1 case consistency (`main.tex:329`)

**현재**:
```latex
These channels differ in discoverability: resource consumption is entirely application-controlled and varies across host implementations, placing it outside server-side evaluation; ...
```

**수정 후**:
```latex
These channels differ in discoverability: resource consumption is entirely application-controlled and varies across Host implementations, placing it outside server-side evaluation; ...
```

**변경 요약**: `host implementations` → `Host implementations` (대문자 H)

**이유**: MCP 스펙은 `Host`를 role 이름으로 대문자화함. L320의 `"Host applications"`와 일치시켜야 함. 소문자 `host`는 §1 안에서 유일한 unicase 불일치.

**단어 변동**: 0

---

## 수정 #5: §1 L330 세 곳 수정

**현재** (전체 문장):
```latex
This discoverability gap means the same agent may appear differently capable depending on which client consumes it---a problem agents must address but currently do not. We ask: does client LLM model identity systematically shape capability consumption, and if so, is this gap behavioral or fundamental; and can instruction-level modifications mitigate it across diverse clients?
```

**수정 후**:
```latex
This discoverability gap means the same agent may appear differently capable depending on which client LLM consumes it---a problem agents must address but currently do not. We ask: does client LLM identity systematically shape capability consumption, and if so, is this gap behavioral or fundamental; and can instruction-level modifications mitigate it across diverse client LLMs?
```

**변경 요약** (세 곳):
1. `which client consumes it` → `which client LLM consumes it`
2. `client LLM model identity` → `client LLM identity` (redundant "model" 제거)
3. `diverse clients` → `diverse client LLMs`

**이유**: `client`가 홀로 등장하면 MCP 표준 Client library와 혼동됨. §1 도입부에서 정의한 `client LLM`으로 끝까지 통일.

**단어 변동**: +2 단어

---

## 수정 #6: §2 L344 (`main.tex:344`)

**현재**:
```latex
For unlisted laws, the client must first call \texttt{eflaw_search}---a two-step workflow with additional latency.
```

**수정 후**:
```latex
For unlisted laws, the client LLM must first call \texttt{eflaw_search}---a two-step workflow with additional latency.
```

**변경 요약**: `the client must first call` → `the client LLM must first call`

**이유**: `client`가 `eflaw_search`를 호출한다는 것은 LLM의 tool invocation 행동. MCP 표준 Client library는 스스로 tool 호출 결정을 하지 않음. `client LLM`으로 명시해야 의미 정확.

**단어 변동**: +1 단어

---

## 수정 #7: §4 L488 (`main.tex:488`)

**현재**:
```latex
The same data routed through different MCP channels produces 0--100\% utilization variance driven by client behavior, not agent design; neither provider nor model recency predicts discovery.
```

**수정 후**:
```latex
The same data routed through different MCP channels produces 0--100\% utilization variance driven by client LLM behavior, not agent design; neither provider nor model recency predicts discovery.
```

**변경 요약**: `client behavior` → `client LLM behavior`

**이유**: §4 Implications의 핵심 주장 중 하나. `client behavior`가 MCP Client library의 행동으로 오해되면 finding 1/2의 결론이 약화됨.

**단어 변동**: +1 단어

---

## 수정 #8: §4 L489 두 곳 수정

**현재** (전체 문장):
```latex
Agent search systems should incorporate \emph{client model identity} as a ranking signal---e.g., via client-conditioned ranking or per-family capability profiles---since an agent's \emph{effective} capability set depends on \emph{how} it exposes data and on which client consumes it.
```

**수정 후**:
```latex
Agent search systems should incorporate \emph{client LLM identity} as a ranking signal---e.g., via client-conditioned ranking or per-family capability profiles---since an agent's \emph{effective} capability set depends on \emph{how} it exposes data and on which client LLM consumes it.
```

**변경 요약** (두 곳):
1. `\emph{client model identity}` → `\emph{client LLM identity}`
2. `on which client consumes it` → `on which client LLM consumes it`

**주의**: `client-conditioned ranking`은 기술 용어(ranking approach의 명칭)이므로 그대로 유지. `client-LLM-conditioned ranking`으로 바꾸지 **말 것**.

**이유**: 이 문장은 논문 전체에서 가장 중요한 contribution statement. 강조(`\emph{}`) 안의 용어가 Abstract의 `client LLM identity`와 정확히 일치해야 독자가 "같은 개념"임을 파악함.

**단어 변동**: +1 단어

---

## 전체 변경 요약 체크리스트

수정 순서는 line number 역순(하단부터)을 권장 — 하단 수정이 상단 line number를 바꾸지 않아 재탐색 필요 없음.

- [ ] **수정 #8** (`L489`): `client model identity` / `which client consumes it` 2곳
- [ ] **수정 #7** (`L488`): `client behavior` → `client LLM behavior`
- [ ] **수정 #6** (`L344`): `the client must first call` → `the client LLM must first call`
- [ ] **수정 #5** (`L330`): 3곳 일괄 수정
- [ ] **수정 #4** (`L329`): `host` → `Host` (대문자)
- [ ] **수정 #3** (`L321`): `Following AgentSearch conventions...` 한 문장 추가
- [ ] **수정 #2** (`L247`): `client model identity` → `client LLM identity`
- [ ] **수정 #1** (`L242`): Abstract 첫 문장 재작성

---

## 컴파일 후 확인사항

1. **2-page 예산**: 총 단어 추가 +20단어 (Abstract +4, §1 +13, §2 +1, §4 +2). `latexmk` 실행 후 PDF가 2 페이지를 초과하지 않는지 확인.

2. **Terminology 통일 검증**: 아래 grep으로 남은 불일치 있는지 확인.
   ```bash
   grep -n "client model identity" assets/paper/extended-abstract/main.tex
   grep -n "which client consumes" assets/paper/extended-abstract/main.tex
   grep -n "client behavior" assets/paper/extended-abstract/main.tex
   grep -n "agents expose capabilities to LLM" assets/paper/extended-abstract/main.tex
   ```
   → 모두 **결과 없음**이어야 정상.

3. **대소문자 Host 검증**:
   ```bash
   grep -n "host implementation" assets/paper/extended-abstract/main.tex
   ```
   → 결과 없음이어야 정상 (`Host implementations`만 남아있어야 함).

---

## 수정하지 않는 것 (의도적으로 유지)

다음 용어는 AgentSearch venue convention 또는 기술 용어라서 **변경하지 않음**:

| 용어 | 위치 | 유지 이유 |
|---|---|---|
| `agent` (Abstract, §3, §4 전반) | 여러 곳 | 수정 #3에서 "agent = MCP server"로 명시 등가성 선언 |
| `client-conditioned ranking` | L489 | 기술 용어 (ranking approach 명칭) |
| `resource-as-tool` conditions | L364, L375, L490 | 조건 카테고리 이름 (MCP Resource primitive와 다름) |
| `agent search systems` | L489 | workshop convention |
| `Resources` (대문자) in L324 | L324 | MCP spec primitive |

---

## 남은 known issue (이 수정으로 해결되지 않음)

다음 두 항목은 **terminology 범위 밖**이라 별도 결정 필요:

1. **L476 R_ns 문장**: `"confirming that tool invocation dominates both alternatives"` — 논리 방향이 뒤집힌 문장. 이전에 논의된 Draft A 수정 필요.

2. **L466 GPT-5.2 softening**: `"GPT-5.2 drops from 5% to 0% under B alone"` — n=250 main harness precision임을 명시하는 softening 필요.

두 항목 모두 교수님과의 미팅에서 별도 논의 권장.
