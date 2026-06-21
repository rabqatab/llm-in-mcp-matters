# Terminology 정리 및 이전 Commitment 정정

**수신**: Daejin Choi 교수님 (corresponding author)
**작성**: 2026-04-14
**목적**: 지난 미팅에서 주신 terminology 피드백 정리, 제가 말씀드렸던 일부 수정 방향에 대한 정정, 그리고 현재 논문(`main.tex`)에 반영된 최종 용어 체계 공유

---

## 1. 먼저 정정드릴 사항 두 가지

지난 미팅에서 제가 말씀드린 두 가지 수정 방향이 실제로는 다른 방식으로 적용되었습니다. 다음과 같이 정정드립니다.

### 1.1 "LLM clients" → 단순히 "LLM"으로 수정하겠다 (정정 필요)

**당시 말씀드린 것**: "LLM clients"를 "LLM"으로 줄이겠다.

**실제 적용**: "LLM clients"를 **"client LLM"**으로 수정했습니다 (단순 "LLM"이 아니라 두 단어 복합어).

**정정 사유**:
- 단순히 "LLM"으로 쓰면 "어느 LLM인지" 모호합니다. Host 안에 있는 LLM인지, 외부 API LLM인지, 서버가 내부적으로 호출하는 LLM인지 구분이 안 됩니다.
- "client LLM"은 **"Host application 안에서 사용자와 대화하며 MCP-exposed capability를 소비하는 LLM"**을 명시적으로 지칭합니다.
- §1 도입부에서 정식 정의되어 있습니다: *"We refer to this LLM—which receives the user's query and decides which tools to invoke—as the client LLM."*
- 추가로, MCP 표준에서 "Client"는 protocol library(Host 안의 JSON-RPC 통신 모듈)를 의미하므로, 단순히 "client"만 쓰면 이 표준 용어와 충돌합니다. "client LLM"이라는 복합 용어로 이 혼동을 피합니다.

### 1.2 "agent system" → "system" 단어만 삭제하겠다 (정정 필요)

**당시 말씀드린 것**: "agent system" 표현에서 "system" 단어만 지우겠다.

**실제 적용**: **§4 두 번째 문장 전체를 재작성했습니다.**

**정정 사유**:
- 원래 문장: *"Agent system should incorporate client LLM identity as a ranking signal…"*
- "system"만 지우면 *"Agent should incorporate ranking signal…"* 이 되는데, 이는 **논리적 모순**입니다. MCP server(본 논문 용어상 "agent")는 ranking을 수행하지 않습니다. Ranking은 agent 검색/추천 시스템의 역할이고, agent/server는 단지 capability를 expose할 뿐입니다.
- 즉 "system"을 단순 삭제하면 "서버가 자기 자신을 ranking한다"는 의미가 되어 어색합니다.
- 이 문장을 정직하게 고치려면 주어와 술어를 모두 재작성해야 합니다.
- **새 문장**: *"Capability assessments of MCP agents should therefore be client-conditioned—reported per client LLM, or aggregated via per-family capability profiles—since an agent's effective capability set depends on how it exposes data and on which client LLM consumes it."*
- 이 수정은 교수님의 "ranking, discovery 모두 제거" 지시도 함께 반영합니다.

---

## 2. MCP 표준 아키텍처 — 교수님 이해 확인 및 정정

지난 미팅 후 교수님께서 말씀주신 이해와 MCP 공식 스펙(modelcontextprotocol.io)을 대조해서 정리드립니다. 교수님의 이해 중 일부는 MCP 스펙과 다르게 되어 있어 정정이 필요합니다.

### 2.1 MCP 공식 구조

```
┌─────────────────────────────────────────────────┐
│        Host Application                           │   ← LLM application (소프트웨어)
│        (예: Claude Desktop, Cursor)                │     사용자가 직접 interact하는 앱
│                                                     │
│   ┌──────────────┐       ┌──────────────┐       │
│   │     LLM      │ ←──→ │  MCP Client  │       │   ← Host 안에 둘 다 있음
│   │ (Claude, GPT) │       │  (library)   │       │   ← LLM은 Host의 구성 요소
│   └──────────────┘       └──────┬───────┘       │
└──────────────────────────────────┼────────────────┘
                                    │
                         JSON-RPC (stdio/HTTP)
                                    │
                                    ▼
                          ┌──────────────────┐
                          │    MCP Server    │   ← 독립 프로세스
                          │  (예: LexLink)    │   ← Capability provider
                          │ Tools/Resources/ │   ← 본 논문 용어: "agent"
                          │    Prompts       │
                          └──────────────────┘
```

### 2.2 교수님 이해와 MCP 표준 대조표

| 교수님께서 이해하신 내용 | MCP 표준 정의 | 정정 |
|---|---|---|
| **Host** = Client가 동작하는 *machine* | **Host** = LLM **application** (Claude Desktop 등) — **소프트웨어**, 기계(하드웨어)가 아님 | Host는 물리적 기계가 아닌 애플리케이션입니다 |
| **LLM은 별도** 컴포넌트 | LLM은 **Host 안에** 있음 — Host가 LLM을 호출하고 대화 루프를 소유함 | LLM은 별도가 아닌 Host의 내부 구성 요소입니다 |
| **Agent** = 3가지 capability를 제공하는 주체 | MCP 스펙에 "Agent"라는 공식 용어는 없습니다. 해당 역할의 정식 명칭은 **Server**입니다 | AgentSearch workshop의 convention에 따라 "agent"와 "MCP server"를 동의어로 사용 |
| **Client = Agent** 같은 것 | 다릅니다. **Client** = Host 안의 *protocol library* (JSON-RPC 담당, LLM 아님). **Server (본 논문의 "agent")** = capability provider (독립 프로세스) | 완전히 다른 층위입니다 |
| **MCP Agent**가 자연어 이해 가능 | **아닙니다.** MCP server는 NLU가 없습니다. 단지 tool description과 schema를 텍스트로 제공할 뿐이며, 이를 자연어로 이해하고 활용하는 것은 **Host 안의 client LLM**의 역할입니다 | NLU는 LLM의 책임이지 Server의 책임이 아닙니다 |

### 2.3 교수님이 정확히 이해하신 부분

다음 사항들은 정확합니다:

- ✅ **MCP는 기존 API 시스템을 wrapper하는 프로토콜**입니다. LexLink도 law.go.kr API를 MCP 표준으로 wrapper한 것입니다.
- ✅ **API 정보를 자연어 description과 함께 LLM에게 전달하고, LLM이 어떤 tool을 사용할지 결정**하는 구조입니다.
- ✅ **"확장된 API"처럼 보이는 것이 MCP의 본질**이 맞습니다. MCP는 특별한 마법이 아닌 "표준화된 tool exposure 프로토콜"일 뿐입니다. LexLink는 100% 올바른 MCP 구현입니다. MCP의 진정한 가치는 **프로토콜 자체의 복잡성이 아니라, 여러 tool provider가 동일한 표준을 따르도록 하는 생태계 효과**에 있습니다.

다만 흐름은 다음과 같이 정정 필요합니다:

> **정정 흐름**: 사용자 쿼리 → **Host**가 LLM과 대화 시작 → LLM이 어떤 tool을 쓸지 결정 → **Host 내부의 Client library**가 해당 tool 호출을 MCP Server에 JSON-RPC로 라우팅 → Server가 결과 반환 → Host가 결과를 LLM에게 전달 → LLM이 최종 응답 생성

여기서 **"Client가 LLM에게 묻는다"**기보다 **"Host가 LLM을 소유하며 LLM의 결정을 MCP Server로 라우팅한다"**는 것이 더 정확한 표현입니다.

---

## 3. 현재 논문에 사용된 최종 Terminology

논문 본문에서 현재 사용 중인 5가지 핵심 용어입니다. 모두 §1 도입부(paragraph 1)에서 정식 정의되어 있습니다.

| 용어 | 정의 | 본문 위치 |
|---|---|---|
| **MCP server** | MCP 표준 용어. Tools, resources, prompts를 MCP 프로토콜로 expose하는 독립 프로세스. 본 논문에서 LexLink가 이에 해당 | Abstract, §1, §3, §4 전반 |
| **Host application** | MCP 표준 용어. LLM과 하나 이상의 MCP Client library를 실행하는 사용자용 앱. 예: Claude Desktop, Cursor | §1 도입부에서 정의 |
| **client LLM** | 본 논문 용어. Host 안에서 사용자 쿼리를 받고 tool 호출을 결정하는 LLM. §1에서 정식 정의됨: *"the LLM which receives the user's query and decides which tools to invoke"* | §1 도입부 정식 정의, 본문 전반 |
| **MCP agent** | AgentSearch workshop venue convention에 따라 "MCP server"와 interchangeable하게 사용. 독자 혼동을 피하기 위해 §1에서 한 문장으로 등가 선언 예정 | Abstract, §1, §4 |
| **channel** | 본 논문 용어. MCP가 capability를 LLM에 도달시키는 세 가지 경로 — Resources, Server instructions, Tool schemas. MCP 표준은 "primitives"라고 부르지만, 본 논문은 "LLM 도달 경로의 차이"를 강조하기 위해 "channel"을 선택함 | §1 도입부 |

---

## 4. 교수님 구체 질문에 대한 답변

### Q1. "LLM Client"가 논문에서 뭘 의미하는지?

**답**: 현재 논문에는 **"LLM Client"라는 용어는 없습니다**. 모두 **"client LLM"**으로 통일되어 있습니다 (어순: **client가 앞, LLM이 뒤**). 이는 "Host 안에서 MCP capability를 소비하는 LLM"을 의미하며, §1 도입부에 정식 정의되어 있습니다.

### Q2. "Agent system"이 뭘 의미하는지?

**답**: **"Agent system"이라는 표현은 삭제되었습니다.** 원래 §4 두 번째 문장("Agent system should incorporate…")은 논리적 모순이 있어(이전 commitment 정정 §1.2 참조), 전체를 재작성했습니다. 새 표현은 "Capability assessments of MCP agents should therefore be client-conditioned"입니다.

### Q3. 3가지 component를 "channel"이라고 부르는지?

**답**: **네, 의도적으로 "channel" 용어를 사용합니다.** MCP 표준은 Tools/Resources/Prompts를 "primitives"라고 부르지만, 본 논문은 다음 이유로 "channel"을 선택했습니다:

1. **"primitive"는 type 분류를 강조** — 정적 구분 (x는 tool, y는 resource)
2. **"channel"은 LLM 도달 경로 차이를 강조** — 동적 구분 (tool은 function-calling API로 도달, instructions는 system prompt로 도달, resources는 host-controlled fetch)

논문의 핵심 claim이 "다른 channel은 다르게 도달하며, LLM은 channel에 따라 다르게 소비한다"이므로 이 framing이 narrative와 호응합니다. 만약 교수님께서 "channel" 대신 다른 용어를 선호하신다면 논의 가능합니다 (예: "component", "delivery channel", "exposure path" 등).

### Q4. MCP가 기존 API의 wrapper 프로토콜인가?

**답**: **네, 정확합니다.** MCP의 본질은 *"기존 API를 tool description과 JSON schema와 함께 LLM에게 표준 방식으로 expose하는 프로토콜"* 입니다. LexLink도 law.go.kr의 기존 API를 MCP 표준으로 wrapper한 것입니다.

### Q5. "MCP Agent가 자연어 이해가 가능한가?"

**답**: **아닙니다.** MCP server 자체는 자연어 이해(NLU) 능력이 없습니다. MCP server의 역할은 다음 세 가지뿐입니다:

1. Tool schema와 description을 expose (텍스트)
2. JSON-RPC 요청을 받으면 해당 tool 실행 후 결과 반환
3. Resource URI를 받으면 해당 content 반환

**자연어를 이해하고 "어떤 tool을 쓸지" 결정하는 것은 전적으로 Host 안의 client LLM의 역할입니다**. 즉 "지능"은 LLM 쪽에 있고, server는 단순한 capability provider일 뿐입니다.

### Q6. "보여주신 것이 그냥 확장된 API 구조인데, 이것을 MCP라고 할 수 있는가?"

**답**: **네, 정확히 그게 MCP입니다.** 교수님의 관찰이 맞습니다 — MCP는 특별한 기술적 마법이 아니라 "tool description + JSON schema + 표준 프로토콜(JSON-RPC over stdio/HTTP)"의 조합일 뿐입니다. LexLink가 보여드린 구조가 바로 MCP의 본질입니다.

MCP의 진정한 가치는 프로토콜 자체의 정교함이 아니라, **"동일한 표준을 따르는 여러 tool provider가 동일한 LLM client에서 상호 운용 가능한 생태계"**를 만드는 데 있습니다. 즉 **프로토콜의 복잡도는 의도적으로 낮고, 표준화의 효과가 크다**는 것이 MCP의 설계 철학입니다.

### Q7. "Client와 Agent는 같은 것인가?"

**답**: **아닙니다. 완전히 다른 층위의 개념입니다.**

- **Client** (MCP 표준 용어) = Host **안에** 있는 **protocol library**. JSON-RPC 담당. LLM이 아닙니다. Python SDK의 `mcp.ClientSession` 같은 것.
- **Agent** (본 논문 venue convention) = MCP **Server** (표준 용어). Independent process. Tool/Resource/Prompt의 capability provider. 예: LexLink.
- 두 개념은 MCP 아키텍처에서 **서로 다른 layer**에 있습니다. Client는 Host **내부**, Agent(Server)는 Host **외부**.

혼란이 생기는 이유: "client"라는 영어 단어가 MCP 표준에서는 "protocol library"를, AgentSearch venue에서는 "사용자 측 LLM/앱"을 뜻하는 경우가 있습니다. 본 논문은 이 혼동을 피하기 위해 **"client LLM"이라는 복합 용어**로 "사용자 측 LLM"을 명확히 표기합니다.

---

## 5. 남은 판단 사항 (교수님 의견 필요)

다음 세 가지는 아직 교수님 의견이 필요한 항목입니다. 미팅 또는 별도 논의에서 결정 부탁드립니다.

### 5.1 Title (L159)

```
Same Agent, Different Discovery: Why Client Model Identity Matters
```

**질문**:
- `"Client Model Identity"`를 body와 통일하여 `"Client LLM Identity"`로 바꿀지?
- `"Discovery"`는 stylistic choice로 유지할지, 아니면 `"Consumption"`으로 바꿀지?
- 완전 재작성(예: *"Same MCP Server, Different Consumption: Why Client LLM Identity Matters"*)까지 고려할지?

**제 의견**: Title은 stylistic 자유도가 높으니 교수님 판단을 따르겠습니다. Body의 `"client LLM identity"`와 통일하는 것이 consistency 관점에서는 선호됩니다.

### 5.2 §3 L476 R_ns 문장

현재 문장: *"In R_ns (search removed), most models revert to embedded data over the lookup tool, confirming that tool invocation dominates both alternatives."*

**문제**: `"tool invocation dominates both alternatives"`가 문장의 앞 절과 논리적으로 반대 방향을 가리킵니다. 앞 절은 "lookup tool을 쓰지 않는다"인데, 뒷 절은 "tool invocation이 지배한다"로 읽힙니다.

**저자 의도**: "R_ns에서 모델이 lookup tool로 substitute하지 않고 embedded data로 회귀한다는 사실은, baseline bias가 *search 특정*이었음을 증명한다"입니다.

**제안 수정안** (Draft A):
> *"Crucially, when search is removed (R_ns), most models revert to embedded data rather than substituting the lookup tool: the baseline bias is specific to eflaw_search, not to tool invocation in general."*

교수님 의견 주시면 적용하겠습니다.

### 5.3 §3 L481 GPT-5.2 backfire precision

현재 문장: *"GPT-5.2 drops from 5% to 0% under B alone (z=3.65, p<0.001), yet recovers to 100% under BC"*

**상황**: 이 수치는 main harness (n=250)에서는 통계적으로 유의미하지만, 제가 수행한 MCP protocol 재현 실험(n=15)에서는 같은 수치가 재현되지 않았습니다. 리뷰어가 작은 샘플로 replicate 시도할 때 discrepancy를 catch할 수 있습니다.

**제안 완화안**:
> *"GPT-5.2 drops from 5% to 0% under B alone (main harness, n=250; z=3.65, p<0.001), yet recovers to 100% under BC"*

`"(main harness, n=250;"` 4단어 추가로 정밀도의 scope를 명시합니다. 주장 자체는 약화되지 않습니다.

---

## 6. 요약

- ✅ Terminology 통일 대부분 완료 (§1 도입부에 MCP server / Host application / client LLM 정식 정의)
- ✅ 교수님의 "LLM Client", "Agent system", "channel" 관련 질문은 모두 논문 본문에 반영됨
- ✅ `"ranking, discovery"` 완전 제거 (§4 L488의 `"predicts consumption"`까지)
- ⚠️ 제가 이전에 말씀드린 수정 방향(LLM clients → LLM, agent system → system 삭제)은 실제로는 다르게 적용됨 (상세 §1 참조)
- 📌 남은 판단: Title, L476 R_ns 문장, L481 GPT-5.2 수치 precision — 미팅에서 함께 결정 요청드립니다

감사합니다.
