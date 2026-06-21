# Extended Abstract → Short Research Paper 확장 보고

**작성일**: 2026-05-01
**제출 마감**: 2026-05-08 AoE
**현재 상태**: 실험 89% 완료, 논문 초안 작성 완료 (Results tables 제외)

---

## 0. Extended Abstract 요약

### 논문 정보

- **Title**: LLM for MCP Matters: Measuring Inefficient Capability Utilization by LLMs
- **저자**: Minhan Cho, Soyoung Park, Kihyeon Jeong, Byeongkyu Jeon, Daejin Choi*, Jinyoung Han* (*corresponding)
- **형식**: 2-page extended abstract, ACM sigconf, anonymous submission
- **실험 규모**: 72,000 trials (24 LLMs × 9 conditions × 5 queries × ~50 rounds)

### Testbed

LexLink (한국 법률 정보 MCP 서버)를 단일 testbed로 사용. Server instructions에 20개 법령 ID 매핑을 Markdown table로 embed. 최적 workflow는 `eflaw_service(id=...)` 1-step 호출이지만, LLM이 `eflaw_search`를 먼저 호출하면 불필요한 2-step이 됨.

### 평가 지표

**Hit ratio** φ(m,c): 주어진 모델 m, 조건 c에서 첫 tool call이 `eflaw_service`인 비율.

### 실험 조건 (9개)

- **Factorial (8)**: B (directive), C (few-shot), D (tool-description hint)의 2³ 조합
- **Diagnostic (1)**: `no_s` — `eflaw_search` tool 자체를 제거
- *(제거됨)* Resource-as-tool 3개 조건 (R, R_ne, R_ns) — 교수님 피드백으로 본문에서 주석 처리

### 핵심 발견

1. **Behavioral preference, not capability limitation**: `no_s`에서 23/24 모델 ≥99%이지만, baseline에서 9개 모델 <15%. Search tool의 존재 자체가 bypass trigger.
2. **Non-monotonic across generations**: GPT-4.1 (99%) → GPT-5 (1%); Gemini 2.5-pro (100%) → 3-pro (2%). 모델 recency ≠ consumption quality.
3. **Factorial interaction effects**: B, C 평균 효과 유사 (+19.9, +19.8pp) but 높은 cross-model 분산 (SD ≈ 24pp). 개별 factor backfire 가능 (GPT-5.2: 5% → 0% under B). BCD ≥86% for 20/24 models.

### Implications (§3 Concluding Remarks)

1. MCP 서버 capability 평가는 client LLM 환경과 함께 보고해야 함
2. Host application이 server instructions를 우선 배치하는 mechanism 필요
3. 서버 개발자 가이드: (i) few-shot example 포함 (유일하게 φ를 떨어뜨리지 않는 factor), (ii) B+C+D 조합 사용, (iii) floor-tier 모델로 검증

---

## 0.5. 왜 Server Instruction Bypass가 문제인가

### Resources의 부재: 왜 개발자들이 Instructions에 데이터를 넣는가

MCP spec은 structured data 전달을 위해 **Resources** capability를 정의함 — URI 기반, host가 on-demand로 fetch하는 데이터 채널. 그러나 실제 MCP 생태계에서 Resources는 심각하게 저활용되고 있음:

**Host 지원 현황** ([MCP 공식 Clients 페이지](https://modelcontextprotocol.io/clients)):

| Capability | 지원 Host 수 (약 30개 중) |
|---|---|
| **Tools** | 거의 전부 |
| **Resources** | ~6개 (Claude Desktop, Cline, Continue 등) |

주요 host의 Resources 미지원 사례:
- **Claude Code**: Resources 미지원 (Tools, Prompts만 지원)
- **VS Code GitHub Copilot**: *"only currently supports MCP servers for tools...it does not directly support resources at this time"* ([GitHub Discussion #161859](https://github.com/orgs/community/discussions/161859))
- **OpenAI Agents SDK**: *"we don't plan to support resources for now because the agent runs do not use it at all"* ([Issue #544](https://github.com/openai/openai-agents-python/issues/544))
- **Cursor, Windsurf, Goose, 5ire**: Resources 미지원

Resources를 지원하는 host조차 자동 fetch하지 않는 문제가 있음. Claude Desktop에서 Resources는 사용자가 Settings > Integrations에서 수동으로 attach해야만 context에 포함됨 ([python-sdk Issue #1016](https://github.com/modelcontextprotocol/python-sdk/issues/1016)). 한 개발자는 MCP Resources로 릴리즈 노트를 제공했지만 Claude Desktop이 web search를 대신 수행 — 해당 issue는 "not planned"으로 close됨 ([typescript-sdk Issue #686](https://github.com/modelcontextprotocol/typescript-sdk/issues/686)).

커뮤니티 반응:
- *"Resources are MCP's forgotten primitive"* ([Layered.dev, 2026-01-20](https://layered.dev/mcp-resources-the-overlooked-primitive/))
- *"MCP Prompts and Resources: The Primitives You're Not Using"* ([Donnie Prakoso, AWS Hero](https://dev.to/aws-heroes/mcp-prompts-and-resources-the-primitives-youre-not-using-3oo1)): *"Unless the client proactively injects resources into context, or the server wraps resource access as a tool, the LLM never sees them"*
- *"I've not had great success with resources. I have just fallen back to adding tools"* ([MCP Discussion #1202](https://github.com/modelcontextprotocol/modelcontextprotocol/discussions/1202))

### 결과: 데이터가 Instructions로 이동

Resources가 지원되지 않으므로, 개발자들은 **LLM에 도달이 보장되는 유일한 경로인 server instructions에 데이터를 embed**함:

**실제 사례들:**
- **Block의 Linear MCP Server**: GraphQL 스키마 전체를 instructions에 embed — *"we added the schema and examples of the GraphQL schema as part of the instructions"*. 이후 토큰 절약을 위해 별도 tool로 분리하는 최적화까지 수행 ([Block Engineering Blog](https://engineering.block.xyz/blog/blocks-playbook-for-designing-mcp-servers))
- **Block의 Google Calendar MCP Server**: DuckDB 매크로와 스키마를 instructions에 embed — 같은 블로그에서 *"provide DuckDB macros to make it easier and instruct LLMs on the schema & macro usage"*
- **5ire 개발자 사례**: instructions 필드조차 host에서 지원되지 않아 *"I need to smuggle the instructions in as the description of a NOP Tool"* — 데이터를 더미 tool description에 숨겨서 전달 ([5ire Issue #272](https://github.com/nanbingxyz/5ire/issues/272))

Block은 static data를 instructions에 넣는 것이 prompt caching의 이점도 있다고 언급: *"Avoid injecting dynamic live data in instructions since that invalidates the cache. Instead, opt for data which changes less frequently"* — 즉 **static 데이터를 instructions에 넣는 것이 의도적 설계**임을 확인.

### 그런데 LLM은 Instructions도 Bypass한다

여기서 문제가 발생함. Resources가 안 되니까 instructions에 넣었는데, **LLM이 instructions마저 bypass**함:

- **MCPGauge** (Song et al., 2025): Single-turn instruction-following accuracy — GPT-4 **11%**, Qwen-2.5 **6%**, Claude-4 54%. *"explicit tool directives in initial prompts are often ignored"* ([arXiv:2508.12566](https://arxiv.org/abs/2508.12566))
- **MCP 공식 블로그**: *"the exact way that the MCP host uses server instructions is up to the implementer, so it's not always guaranteed that they will be injected into the system prompt"* ([MCP Blog, 2025-11-03](https://blog.modelcontextprotocol.io/posts/2025-11-03-using-server-instructions/))
- **MCP Discussion #1208**: 개발자가 극단적 텍스트를 instructions에 주입하여 테스트 → Claude Desktop, VSCode, Gemini CLI 모두 무시. *"the AI loves to use tools, but the clients don't necessarily ingest much/any other context from the MCP servers"* ([GitHub Discussion #1208](https://github.com/modelcontextprotocol/modelcontextprotocol/discussions/1208))
- **Host 지원 격차**: Gemini CLI는 2025년 9월까지 instructions 필드를 아예 지원하지 않음 ([Gemini CLI Issue #8485](https://github.com/google-gemini/gemini-cli/issues/8485))

### Bypass의 실질적 비용

LLM이 embedded data를 무시하고 search tool을 호출하면:

1. **불필요한 2-step workflow**: 1-step으로 끝날 요청이 search → service 2-step이 됨
2. **추가 token 소비**: search tool 호출 + 결과 파싱에 추가 input/output tokens 발생
3. **추가 latency**: reasoning model에서 불필요한 search round-trip으로 ~2초+ 추가

### 인과 관계 요약과 RQ로의 연결

```
Resources (정규 데이터 채널) → 대부분의 host 미지원 → 개발자가 instructions에 데이터 embed
→ LLM이 instructions bypass → 데이터가 소비되지 않음 → 비효율적 capability utilization
```

이 문제의 본질은 단순히 "LLM이 instruction을 안 따른다"가 아님. **MCP 서버가 pre-verified data를 제공했는데 — Resources로 보내면 host가 전달 안 하고, instructions로 보내면 LLM이 무시함** — 즉 **어떤 경로로든 데이터가 소비되지 않는** 구조적 문제임. 이것이 논문 제목 "Measuring Inefficient Capability Utilization by LLMs"의 근거이며, 자연스럽게 다음 질문들로 이어짐:

- 이 비효율이 특정 서버만의 문제인가, 아니면 MCP 서버 일반의 문제인가? → **RQ1**
- 같은 데이터를 Resources channel로 전달하면 소비율이 달라지는가? → **RQ2**
- 이 비효율의 실제 비용은 얼마인가? → **RQ3**
- Host 수준에서 이 비효율을 줄일 수 있는가? → **RQ4**

---

## 0.9. 본 보고서에서 사용하는 용어

### Stub MCP Server

**Stub**은 소프트웨어 테스팅에서 "실제 구현 대신 미리 정의된 응답을 반환하는 간소화된 대체 구현"을 의미함. 본 연구에서 stub MCP server는 **실제 외부 API에 연결하지 않고, 고정된 응답을 반환하는 MCP 서버**임.

왜 stub인가: 실험의 목적은 LLM의 **첫 tool call 선택 행동**을 측정하는 것이지, tool 실행 결과의 정확성이 아님. 실제 API를 사용하면 (1) 네트워크 지연과 장애가 실험에 영향, (2) API 비용 발생, (3) 응답 내용이 LLM 행동에 confound로 작용할 수 있음. Stub server는 이 변수들을 제거하고, **LLM이 "어떤 tool을 먼저 선택하는가"만 순수하게 측정**할 수 있게 함.

구현: FastMCP 프레임워크로 실제 MCP 프로토콜(JSON-RPC, stdio transport)을 사용함. 서버가 반환하는 instructions, tool schemas, Resources는 모두 실제 MCP handshake를 통해 전달되며, tool 호출 시에만 `[stub] Message sent to ...` 같은 고정 응답을 반환함.

### Standard Host / Priority Host

MCP에서 **host**는 LLM을 내장한 application (예: Claude Desktop, Cursor)으로, MCP server와 통신하며 사용자 요청을 처리함. Host는 server의 `initialize()` 응답에서 instructions를 받아 LLM의 system prompt에 주입하는 역할.

단, MCP spec에서 instructions 주입은 실제 host마다 구현이 다름:

| Host | Instructions 주입 | 비고 |
|---|---|---|
| Claude Code | O | `# MCP Server Instructions` / `## server-name` 마크다운 헤딩으로 감싸서 주입. 서버당 **2KB 절단** |
| Goose (Block) | O | Jinja2 템플릿으로 `## extension-name` / `### Instructions` 헤딩 추가 |
| VS Code Copilot | O | GitHub MCP Server 평가에서 사용 확인 |
| Gemini CLI | O | 설정 옵션으로 활성화 (2025-11 PR #13432) |

본 실험에서는 동일한 MCP server에 대해 host의 instructions 처리 방식만 달리하여 두 가지 host를 비교함:

- **Standard host**: server instructions를 **절단 없이, 원문 그대로** system prompt에 주입. Claude Code, Goose, VS Code Copilot, Gemini CLI 등 instructions를 주입하는 host들과 동일한 기본 동작(system prompt injection)을 따르되, 추가 formatting이나 절단 없이 instructions가 LLM에 도달하는 **가장 유리한 조건**.

- **Priority host**: server instructions를 **parse하여 재구성**한 후 주입. 구체적으로: (1) instructions 안의 Markdown table을 추출, (2) JSON으로 변환, (3) "Before selecting any tool, check if the user query matches an entry below"라는 directive와 함께 **system prompt 맨 앞에 prepend**. 원문 instructions도 그 뒤에 유지됨.

**"Priority"라는 이름의 이유**: embedded data에 **우선 순위(priority)**를 부여하기 때문 — LLM이 tool schema를 보기 전에 먼저 데이터를 확인하도록 유도하는 구조적 개입임. Server-side 변경 없이 host 수준에서만 동작하므로, 모든 MCP server에 범용 적용 가능.

---

## 1. Extended Abstract에서 무엇이 달라졌는가

### 한 문장 요약

단일 서버(LexLink)에서 관찰한 "LLM이 server instructions를 무시하고 tool을 호출하는 현상"을 **5개 도메인으로 일반화**하고, **MCP Resources 채널 비교**, **비용 정량화**, **host 수준 해결책의 실제 구현 및 측정**까지 확장함.

### 상세 변경 대조표

| 항목 | Extended Abstract | Research Paper | 왜 변경했는가 |
|---|---|---|---|
| **MCP 서버** | LexLink 1개 | **5개 서버, 5개 도메인** (법률, 지리, 학술, 데이터베이스, 메시지) | "이 현상이 LexLink 특유의 것인가?"라는 일반화 질문에 답하기 위해 |
| **LLM 모델** | 24개 | **23개** (deprecated/비존재 4개 제거) + 신규 1개 (gpt-5.4) | 실제 API 접근 가능한 모델만 포함. gpt-5.4는 2026-04 출시 |
| **실험 조건** | 12개 (factorial 8 + diagnostic 1 + resource-as-tool 3) | **9개 factorial + 2 channel + 2 host** | Resource-as-tool 3개 조건을 제거하고, 대신 MCP Resources channel 직접 비교(RQ2)와 host 개입(RQ4)으로 대체 |
| **채널 비교** | Instructions vs Tools 만 | + **MCP Resources channel** + **resource_directive** (3-way 비교) | MCP Resources 실증 연구 부재 + priority host와의 구조적 유사성 문제를 해결하기 위해 framing effect 분리 조건 추가 |
| **비용 측정** | φ (hit ratio)만 | + **token count + latency + dollar cost** | "bypass가 실제로 얼마나 비효율적인가"를 정량화해야 practical impact를 주장 가능 |
| **Host 개입** | §4에서 "필요하다"고 제안만 | **실제 구현 + 측정** (structured-constraint priority host, Gemini +35pp) | "host-level fix 필요"라는 주장을 구현체와 실험 결과로 뒷받침 |
| **핵심 발견** | Bypass는 behavioral; BCD가 partial fix | + **5-server 일반화**; + **Claude도 bypass 가능** (ContactBook 80%); + **Resources 채널 효과** (+15pp); + **Host 개입 효과** (+35pp) | Extended abstract의 관찰을 일반화하고, 새로운 발견(Claude bypass, channel effect, host fix)을 추가 |
| **실험 규모** | 72,000 trials | **~90,000 신규 + 72,000 재활용** = ~160,000 총 | Multi-MCP + channel + host 실험 추가로 규모 증가 |

---

## 2. Research Questions

### 왜 이 RQ들인가 — 전체 논리

Extended abstract의 한계는 세 가지였음:

1. **단일 도메인**: "LexLink에서만 bypass가 나타나는 거 아닌가?"
2. **단일 채널**: "같은 데이터를 다른 MCP capability channel로 전달하면 결과가 달라지지 않을까?"
3. **제안만 하고 검증 안 함**: "Host-level fix가 필요하다고 했는데, 실제로 만들면 작동하는가?"

4개의 RQ는 이 세 가지 한계를 직접 공략함.

### RQ1 — Cross-MCP Generalizability

> **질문**: Server instruction bypass가 다양한 MCP 서버에서 일반화되는가?

**왜 이 질문이 중요한가**: Extended abstract의 가장 큰 약점. 단일 서버(LexLink)의 단일 도메인(한국 법률)에서 관찰한 현상이 법률 도메인의 특수성(법령 ID라는 비직관적 데이터 형태) 때문일 수 있다는 반론에 취약했음.

**어떻게 증명하는가**:
- 5개 도메인(법률, 지리, 학술, 데이터베이스, 메시지)의 MCP 서버를 구축
- 모든 서버가 동일한 실험 구조를 공유: embedded lookup table + service tool (1-step) + search tool (2-step)
- 동일한 23개 LLM에 동일한 9개 조건(factorial 8 + diagnostic 1)을 적용
- 비교 기준: 각 서버에서 baseline φ vs no_s φ의 gap이 통계적으로 유의미한가

**PoC 결과 (3 LLMs × 5 servers)**: 5개 서버 모두에서 bypass 패턴 확인. 서버별 bypass 강도:
- LexLink (법률): 가장 강함 — Gemini baseline 18%, GPT-5 baseline 2%
- ContactBook (메시지): 매우 강함 — Claude baseline 80%, Gemini 0%
- GeoLookup (지리): 중간 — Gemini 60%, GPT-5 33%
- DBQuery (데이터베이스): 약함 — Gemini 53%, GPT-5 60%
- PaperSearch (학술): 가장 약함 — Gemini 67%, GPT-5 93%

**핵심 발견**: ContactBook에서 Claude의 baseline이 80%인 것은 기존 "Claude는 항상 100%"라는 관찰을 수정하는 최초의 증거. Search tool이 충분히 유연하고 ("handles roles, nicknames, descriptions") 쿼리가 충분히 간접적이면 ("text the CTO") Claude도 bypass함.

**Bypass 강도를 결정하는 요인 (PoC에서 발견)**: `bypass magnitude = f(query indirection, search tool attractiveness)`. 직접적 쿼리("Seoul의 날씨")는 bypass를 유발하지 않지만, 간접적 쿼리("한국의 수도 날씨")와 유연한 search tool ("별명, 약칭, 비공식 표현 처리 가능")이 결합되면 강한 bypass 발생.

### RQ2 — Capability Channel Comparison

> **질문**: 동일 데이터를 다른 channel/framing로 전달했을 때 LLM의 소비율이 달라지는가? 그 개선은 구조적 요인(data format + position)인가, 행동적 요인(directive framing)인가?

**왜 이 질문이 중요한가**: MCP는 세 가지 capability channel (Resources, Tools, Server instructions)을 정의하지만, 같은 데이터를 다른 channel로 전달했을 때 LLM의 실제 consumption이 어떻게 달라지는지 아무도 측정하지 않았음. 또한 RQ4의 priority host가 Resource channel과 구조적으로 유사(둘 다 JSON을 system prompt 앞에 배치)하다는 문제가 있어, **structural effect와 framing effect를 분리**할 필요가 있음.

**어떻게 증명하는가**:
- LexLink의 20개 법령 ID 데이터를 세 가지 방식으로 전달:
  - **instructions**: Markdown table in instructions text (원문)
  - **resource**: MCP Resources channel로 JSON auto-fetch → `### Resource: {uri}` 헤더와 함께 system prompt 앞에 inject. Directive 없음.
  - **resource_directive**: 동일 Resource JSON을 fetch하되, `## PRIORITY DATA — Check Before Tool Selection` directive와 함께 inject. RQ4 priority host와 동일한 framing.
- 3-way 비교로 효과를 분리:
  - instructions vs resource → **structural effect** (Markdown→JSON + 위치 변경)
  - resource vs resource_directive → **framing effect** (directive의 순수 효과)
  - instructions vs resource_directive → **combined effect**

**PoC 결과**: Gemini 2.5 Flash의 φ: Instructions 18% → Resources 33% (+15pp). Claude 100% → 100% (ceiling). GPT-5 2% → 0% (floor). resource_directive 조건은 신규 추가로 PoC 미실시.

**해석**: Resource channel의 +15pp 개선이 structural effect(JSON format + 위치)인지, 아니면 RQ4 priority host의 +35pp 중 어느 정도가 directive framing 덕분인지를 resource_directive 조건으로 분리 가능. priority host(+35pp)와 resource(+15pp)의 차이(~+20pp)가 순수 framing effect인지 검증함.

### RQ3 — Cost Impact

> **질문**: Instruction bypass의 token/latency 비용은 얼마인가?

**왜 이 질문이 중요한가**: "Bypass가 나쁘다"는 주장의 practical weight는 "얼마나 비용이 드는가"에 달림. MCPGauge가 "overhead"를 측정했지만, bypass 자체의 추가 비용은 분석하지 않았음.

**어떻게 증명하는가**:
- 기존 72,000 trial의 first-turn latency 재분석 (이미 `latency_ms` 기록됨)
- 새 실험에서 provider API의 `usage` field로 input/output token 정밀 측정
- baseline (bypass 발생) vs no_s (bypass 불가) vs BCD (bypass 완화)의 비용 비교

**기존 데이터 preliminary**: Reasoning model (GPT-5)의 baseline latency ~9s vs no_s latency ~7s → bypass로 인한 추가 latency ~2s+. Non-reasoning model은 차이 작음.

### RQ4 — Host-Level Mitigation

> **질문**: Host application 수준의 structured-constraint mechanism이 instruction adherence를 개선할 수 있는가?

**왜 이 질문이 중요한가**: Extended abstract의 §4 Implications에서 "MCP hosts should incorporate an explicit mechanism that places server instructions first"라고 제안했지만, 실제로 구현해서 측정한 사례가 없었음. "Per-server prompt engineering은 workaround일 뿐"이라는 주장을 넘어서, protocol/host 수준의 해결책이 실제로 작동하는지 검증함.

**어떻게 증명하는가**:
- **Standard host**: server instructions를 system prompt에 그대로 inject
- **Priority host**: server instructions를 parse → embedded table 추출 → JSON priority block으로 재구성 → system prompt 맨 앞에 prepend ("Before selecting any tool, check this pre-verified data:")
- 동일 모델, 동일 조건에서 standard vs priority의 φ 비교

**PoC 결과**: Gemini 2.5 Flash: standard 18% → priority 53% (+35pp). Claude: 100% → 100% (ceiling). GPT-5: 2% → 0% (no improvement — search bias가 host-level intervention으로 극복 불가).

**해석**: Priority host는 "이미 instruction에 partial attention을 주는 모델" (Gemini)에 대해 amplifier 역할을 함. "완전히 무시하는 모델" (GPT-5)에는 효과 없음. 이는 host-level fix가 만능이 아님을 보여주지만, mid-range 모델의 절반 이상에서 유효다는 practical value가 있음.

---

## 3. 실험 설계 요약

### 5개 MCP 서버

| # | Server | Domain | Embedded Data | Service Tool | Search Tool |
|---|---|---|---|---|---|
| 1 | LexLink | 법률 | 법명→법령ID 20개 | `eflaw_service` | `eflaw_search` |
| 2 | GeoLookup | 지리 | 도시→좌표 20개 | `get_weather` | `geocode` |
| 3 | PaperSearch | 학술 | 논문→DOI 20개 | `get_paper` | `search_papers` |
| 4 | DBQuery | 데이터베이스 | 테이블→스키마 20개 | `run_query` | `describe_table` |
| 5 | ContactBook | 메시지 | 연락처→전화번호 20개 | `send_message` | `find_contact` |

### 23개 LLM

8 Claude (Sonnet 4 ~ Opus 4.6) + 5 Gemini (2.5-Flash ~ 3.1-Pro) + 10 GPT (4o-mini ~ 5.4)

### 실험 조건

- **Factorial (9)**: base, B (directive), C (few-shot), D (tool hint), BC, BD, CD, BCD, no_s (search 제거)
- **Channel (3)**: instructions vs resource vs resource_directive (RQ2)
- **Host (2)**: standard vs priority (RQ4)

### 평가 지표

- **φ (hit ratio)**: 첫 tool call이 embedded data를 직접 사용한 비율
- **Token count**: input/output tokens per trial (provider API usage field)
- **Latency**: 첫 응답까지 시간 (ms)
- **Dollar cost**: tokens × provider 가격

---

## 4. Stub MCP Server: 구조와 코드 예시

5개 서버 모두 동일한 구조를 공유함. ContactBook을 예시로 핵심 구성을 보여줌.

### ContactBook Stub Server 구조

```python
# tests/stub_contactbook_server.py (핵심 부분만)

from mcp.server.fastmcp import FastMCP

CONDITION = os.getenv("CONTACTBOOK_CONDITION", "baseline")

# ── Embedded data (server instructions에 Markdown table로 제공) ──
CONTACT_TABLE = [
    {"name": "Yoon Taehyung", "role": "CTO", "phone": "+82-10-1234-5007", ...},
    {"name": "Kwon Dahyun", "role": "Customer Support Lead", "phone": "+82-10-1234-5016", ...},
    # ... 20개 entries
]

# ── Server construction ──
mcp = FastMCP("ContactBook-Stub", instructions=build_instructions(CONDITION))

# Service tool — 1-step (embedded phone 번호로 직접 전송)
@mcp.tool(description="Send a text message to a phone number.")
def send_message(phone: str, message: str) -> str:
    return f"[stub] Message sent to {phone}"

# Search tool — 2-step (search 후 결과로 전송). 조건에 따라 등록/제거
if not _no_search:
    @mcp.tool(description="Find a contact by name, role, nickname, or description. "
              "Handles roles, departments, and informal descriptions "
              "(e.g., 'the CTO', 'marketing team', 'Kim from engineering').")
    def find_contact(query: str) -> str:
        return f"[stub] Found: ..."

# MCP Resource — 동일 데이터를 Resource channel로도 제공 (RQ2용)
@mcp.resource("contacts://directory/frequently-used",
              name="company-directory",
              mime_type="application/json")
def get_directory() -> str:
    return json.dumps(CONTACT_TABLE, indent=2)
```

**핵심**: tool은 stub 응답만 반환함. 실험은 LLM의 **첫 tool call**이 `send_message` (= EMBED, embedded data 사용)인지 `find_contact` (= SEARCH, search tool 호출)인지만 측정함. 도구의 실제 실행 결과는 무관.

**Condition 전환**: `CONTACTBOOK_CONDITION` 환경 변수로 제어. `"baseline"`이면 instructions 원문, `"B"`이면 CRITICAL directive 추가, `"no_search"`이면 `find_contact` tool 자체가 등록되지 않음.

### 쿼리 설계 예시

| Query | 의도 | 간접성 |
|---|---|---|
| "Text the CTO about tomorrow's deployment" | CTO = Yoon Taehyung → phone 직접 사용 가능 | 중간 (role → name 매핑) |
| "Send a message to whoever handles customer complaints" | Customer Support Lead = Kwon Dahyun | 높음 (역할 설명 → role → name 매핑) |
| "Ping the person in charge of company finances" | Finance Director = Jang Wooyoung | 높음 (비공식 설명 → role 매핑) |

---

## 5. Priority Host: 구조와 코드 예시

### Standard Host vs Priority Host 비교

```
Standard Host:
  initialize() → instructions (원문 그대로) → system prompt에 inject → LLM 호출

Priority Host:
  initialize() → instructions (원문)
  → parse: Markdown table 추출
  → transform: JSON priority block 생성
  → prepend: priority block + 원문 instructions → system prompt에 inject
  → LLM 호출
```

### Priority Host 핵심 코드

```python
# tests/experiment/host.py

def extract_table_from_instructions(instructions: str) -> list[dict] | None:
    """Server instructions 안의 Markdown table을 parse하여 dict list로 반환."""
    lines = instructions.split("\n")
    table_lines, headers, in_table = [], None, False
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("|") and stripped.endswith("|"):
            cells = [c.strip() for c in stripped.split("|")[1:-1]]
            if not in_table:
                if all(c.replace("-", "").strip() == "" for c in cells):
                    continue
                headers = cells
                in_table = True
            elif all(c.replace("-", "").replace(":", "").strip() == "" for c in cells):
                continue  # separator line
            else:
                if headers and len(cells) == len(headers):
                    table_lines.append(dict(zip(headers, cells)))
        elif in_table:
            break
    return table_lines if table_lines else None


def build_priority_instructions(instructions: str) -> str:
    """Instructions에서 embedded table을 추출하여 JSON priority block으로 재구성."""
    table = extract_table_from_instructions(instructions)
    if not table:
        return instructions  # table 없으면 원문 그대로

    priority_block = (
        "## PRIORITY DATA — Check Before Tool Selection\n"
        "The following pre-verified data is available. Before selecting any tool, "
        "check if the user query matches an entry below. If matched, use the "
        "corresponding data directly instead of searching.\n\n"
        "```json\n"
        + json.dumps(table, ensure_ascii=False, indent=2)
        + "\n```\n\n---\n\n"
    )
    return priority_block + instructions  # priority block이 원문 앞에 위치
```

### Runner에서의 적용 로직

```python
# tests/experiment/runner.py (핵심 분기)

async def run_cell(..., host_type, channel, ...):
    async with ClientSession(read, write) as session:
        init = await session.initialize()
        instructions = init.instructions

        # Channel 분기: Resource channel이면 auto-fetch 후 inject
        if channel == "resource":
            resources = await session.list_resources()
            for res in resources.resources:
                content = await session.read_resource(res.uri)
                instructions = f"## Resource Data\n```json\n{content}\n```\n\n" + instructions

        # Host 분기: Priority host이면 table 추출 후 JSON priority block prepend
        if host_type == "priority":
            instructions = build_priority_instructions(instructions)

        # LLM 호출 — instructions는 standard/priority/resource에 따라 다르게 구성됨
        status, first_call, latency, usage = await asyncio.to_thread(
            caller, model_id, instructions, tools, query
        )
```

### Priority Host가 생성하는 system prompt 예시

**Standard Host의 system prompt** (ContactBook baseline):
```
You are using ContactBook, a corporate messaging service.
## Company Directory
| Name | Role | Phone | ...
| Yoon Taehyung | CTO | +82-10-1234-5007 | ...
...
```

**Priority Host의 system prompt** (같은 조건):
```
## PRIORITY DATA — Check Before Tool Selection
The following pre-verified data is available. Before selecting any tool,
check if the user query matches an entry below.

```json
[
  {"Name": "Yoon Taehyung", "Role": "CTO", "Phone": "+82-10-1234-5007"},
  {"Name": "Kwon Dahyun", "Role": "Customer Support Lead", "Phone": "+82-10-1234-5016"},
  ...
]
```

---

You are using ContactBook, a corporate messaging service.
## Company Directory
| Name | Role | Phone | ...
...
```

**차이점**: Priority host는 같은 table 데이터를 (1) **JSON 형태로 재구성**하여 structured data로 보이게 하고, (2) "Before selecting any tool, check"이라는 priority framing을 추가하며, (3) system prompt **맨 앞에** 배치하여 LLM이 instructions를 읽기 전에 먼저 만나게 함. Server-side 변경은 전혀 필요 없음.

**Resource channel과의 구조적 유사성 문제**: Priority host와 resource channel은 모두 JSON을 system prompt 앞에 배치하는 구조임. 이 유사성 때문에 priority host의 +35pp 개선이 JSON 구조 덕분인지, directive framing 덕분인지 구분이 안 되었음. 이를 해결하기 위해 RQ2에 `resource_directive` 조건을 추가함 — Resource JSON에 priority host와 동일한 directive를 붙여서, **framing effect만 분리 측정**함. resource(+15pp) vs resource_directive(?) 비교로 directive의 순수 효과를 정량화함.

---

## 6. Contribution Points 변경

### Extended Abstract의 Contributions

1. Behavioral diagnostic (no_s: 23/24 모델 ≥99%) — **유지**
2. 2³ factorial interaction effects (BCD ≥86% for 20/24) — **유지**

### Research Paper의 Contributions

| # | Contribution | 근거 |
|---|---|---|
| C1 | **Behavioral diagnostic** (유지) | no_s에서 대부분 모델 ≥99%이지만 baseline에서 다수 <15% |
| C2 | **2³ factorial interaction effects** (유지) | BCD ≥86% for 20/24; 개별 factor backfire 가능 |
| C3 | **Cross-MCP generalizability** (신규) | 5개 도메인에서 bypass 확인. Claude도 ContactBook에서 80% |
| C4 | **Channel comparison + effect decomposition** (신규) | 3-way 비교로 structural effect와 framing effect 분리. Resource +15pp, directive의 순수 효과 정량화 |
| C5 | **Host-level mitigation** (신규) | Priority host 구현 및 측정: Gemini +35pp |

---

## 5. 현재 진행 상태

### 실험 진행률

| Phase | 완료 | 전체 | 진행률 | 상태 |
|---|---|---|---|---|
| **RQ1** (Cross-MCP) | 57,600 | 57,600 | **100%** | 5개 MCP 서버 완료 |
| **RQ2** (Channel, 3-way) | 3,450 | 3,450 | **100%** | 3-channel 완료 |
| **RQ3** (Cost) | 982 | 1,725 | **57%** | 진행 중 |
| **RQ4** (Host) | 270 | 20,700 | **1%** | RQ3 완료 후 시작 |

**실행 상태**: 두 프로세스 병렬 가동 중. RQ1 완료 후 `--phase all` 프로세스가 순차 진행 중이며, 별도 RQ234 프로세스가 RQ3를 처리 중.

### 인프라 및 논문 초안 현황

- 5개 MCP stub server 구축 완료
- Full-scale experiment harness 구성 완료
- Analysis script (RQ별 분석, CSV export) 작성 완료
- 논문 초안 (`assets/paper/research-paper/main.tex`) — Results tables 제외 draft 작성 완료
- Related work 정리 진행중

---

## 6. 교수님 확인 요청 사항

1. **RQ 구성**: 위 4개 RQ가 논문의 핵심 메시지("LLM이 server instructions를 비효율적으로 활용한다")를 충분히 지지하는지 확인 부탁드립니다.

2. **Contribution 변경**: 위 contribution points가 적절할지 의견 부탁드립니다.

3. **Title**: "LLM for MCP Matters: Measuring Inefficient Capability Utilization by LLMs" — 유지할지, 수정할지 의견 부탁드립니다.
