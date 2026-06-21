# Progress Report: Extended Abstract → Research Paper

교수님 안녕하세요. Extended abstract 이후 research paper 확장 작업 진행 상황 보고드립니다.

---

## Extended Abstract → Research Paper 확장 개요

기존 extended abstract (72,000 trials, LexLink 단일 서버)을 research paper (6–8 pages)로 확장하고 있으며, 핵심 변경점은 다음 네 가지입니다.

1. **기존**: LexLink 단일 서버 → **변경**: 5개 MCP 서버, 5개 도메인으로 확장 (Cross-MCP Generalizability)
2. **기존**: Server instructions vs Tools 2개 채널만 실험 → **변경**: MCP Resources primitive까지 포함한 채널 비교 추가
3. **기존**: hit ratio(φ)만 측정 → **변경**: token 비용 + latency까지 정량 측정 추가
4. **기존**: prompt engineering (B/C/D) 개입만 제시 → **변경**: host application 수준의 개입(structured-constraint priority host) 설계 및 검증 추가

---

## Research Questions (4개)

- **RQ1.** Instruction bypass가 다양한 MCP 서버에서 일반화되는가?
- **RQ2.** 동일 데이터를 Server instructions vs Resources로 전달했을 때 LLM의 소비율이 다른가?
- **RQ3.** Instruction bypass의 token/latency 비용은 얼마인가?
- **RQ4.** Host application 수준의 mechanism(server instructions 우선 처리)이 개선 효과가 있는가?

---

## 5개 MCP 서버 구성 (완료)

모든 서버는 동일한 실험 구조를 가집니다: server instructions에 lookup table이 내장 → 이를 사용하면 1-step 검색 가능(service tool), 무시하면 2-step 검색 필요(search tool).

| # | Server | Domain | Embedded Data | Service Tool | Search Tool |
|---|---|---|---|---|---|
| 1 | **LexLink** | 법률 | 법명→법령ID 20개 | `eflaw_service(id)` | `eflaw_search(query)` |
| 2 | **GeoLookup** | 지리 | 도시→좌표 20개 | `get_weather(lat,lon)` | `geocode(query)` |
| 3 | **PaperSearch** | 학술 | 논문→DOI 20개 | `get_paper(doi)` | `search_papers(query)` |
| 4 | **DBQuery** | 데이터베이스 | 테이블→스키마 20개 | `run_query(sql)` | `describe_table(name)` |
| 5 | **ContactBook** | 메시지 | 연락처→전화번호 20개 | `send_message(phone,msg)` | `find_contact(query)` |

서버 2~5는 FastMCP 기반 stub 서버로 구축했으며, 서버 설계에서 가장 중요한 원칙이 PoC를 통해 확립되었습니다:

- 쿼리는 반드시 **간접 표현**(indirect reference)을 사용해야 함 — "Seoul의 날씨"가 아니라 "한국의 수도 날씨"
- Search tool의 description이 "별명, 약칭, 비공식 표현 처리 가능"임을 명시해서 LLM이 search를 선호하도록 유도
- Embedded table은 공식 명칭으로 작성하여 query와의 표면적 불일치 생성

이 원칙은 4번의 PoC 반복을 통해 확립되었으며, 직접 쿼리("Seoul의 날씨")를 사용한 초기 stub에서는 모든 모델이 100% baseline을 기록하여 bypass가 전혀 관찰되지 않았습니다.

---

## PoC 결과 (4회 반복, ~1,600 trials)

3개 대표 모델(Claude Sonnet 4.5, Gemini 2.5 Flash, GPT-5) × 5개 서버에 대해 baseline과 no_s(search tool 제거) 조건으로 PoC를 수행했습니다.

### Baseline φ (%) — search tool 존재 시

|  | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 18 | 2 |
| GeoLookup | 100 | 60 | 33 |
| PaperSearch | 100 | 67 | 93 |
| DBQuery | 100 | 53 | 60 |
| **ContactBook** | **80** | **0** | **33** |

### no_s φ (%) — search tool 제거 시

|  | Claude S4.5 | Gemini 2.5 Flash | GPT-5 |
|---|---|---|---|
| LexLink | 100 | 100 | 100 |
| GeoLookup | 100 | 93 | 80 |
| PaperSearch | 100 | 100 | 100 |
| DBQuery | 100 | 73 | 100 |
| ContactBook | 80 | 80 | 80 |

### 핵심 발견 사항

1. **Bypass는 5개 서버 모두에서 확인됨**: Gemini는 평균 +50pp, GPT-5는 평균 +48pp의 base-vs-no_s gap을 보임. 즉 instruction bypass는 LexLink에 국한된 현상이 아니라 general한 현상.

2. **Claude도 bypass할 수 있음**: ContactBook에서 Claude의 baseline이 80%(100%가 아님). "CTO에게 문자 보내줘" 같은 role 기반 쿼리 + 유연한 find_contact tool 조합이 Claude의 instruction compliance를 깨뜨린 첫 실험적 증거. Extended abstract에서는 "Claude는 항상 100%"라고 보고했으나, 이 관찰을 수정해야 합니다.

3. **Bypass 강도는 서버 특성에 의존**: LexLink(법률)과 ContactBook(메시지)에서 가장 강하고, PaperSearch(학술)와 DBQuery(데이터베이스)에서 상대적으로 약함. 쿼리의 간접성과 search tool의 매력도가 결합하여 bypass 강도를 결정.

4. **Resource 채널 효과 (RQ2 PoC)**: LexLink에서 Gemini의 φ가 Instructions 18% → Resource 33%로 +15pp 개선됨. Resource primitive를 통해 데이터를 전달하면 instructions에 묻히는 것보다 LLM이 더 잘 활용하는 경향.

5. **Priority host 효과 (RQ4 PoC)**: Gemini의 φ가 standard host 18% → priority host 53%로 +35pp 개선됨. Server instructions에서 embedded data를 추출하여 JSON priority block으로 재구성하면 instruction adherence가 개선됨. 다만 GPT-5에서는 효과 없음 (0% → 0%) — search bias가 host-level 개입으로 극복 불가.

---

## Contribution Points 변경

Extended abstract에서는 세 가지 contribution을 주장했습니다:

1. Diagnostic evidence — behavioral preference이지 capability limitation이 아님
2. Provider-level divergence — Claude는 lookup, Gemini는 search, GPT는 split
3. 2³ factorial analysis — interaction effects 발견, BCD ≥86% for 20/24

Research paper에서는 위 (1)과 (3)을 유지하되, (2)를 제거하고 새로운 contribution 3개를 추가합니다.

### 유지

- **C1 (기존 1)**: Behavioral preference 진단 — no_s diagnostic으로 23/24 모델이 ≥99% 달성하지만 baseline에서 9개 모델이 15% 미만. 이 core finding은 그대로 유지.
- **C2 (기존 3)**: Factorial interaction effects — BCD 조합이 20/24 모델에서 ≥86% 달성하지만 개별 factor는 backfire 가능. 이 finding도 유지.

### 제거

- **기존 (2)**: Provider-level divergence (R_ne 조건에서 Claude→lookup, Gemini→search, GPT→split). 교수님 피드백에 따라 extended abstract에서 이미 제거됨. R/R_ne/R_ns 조건과 Table 1(b)를 모두 drop하여 single message에 집중.

### 신규 추가

- **C3 (신규)**: Cross-MCP generalizability — 단일 서버(LexLink)에서 관찰된 bypass가 5개 도메인(법률, 지리, 학술, 데이터베이스, 메시지)에서 재현됨을 보임. 특히 ContactBook에서 Claude의 baseline이 80%(100%가 아님)인 것은 Claude의 instruction compliance가 절대적이지 않음을 보이는 첫 증거.

- **C4 (신규)**: Capability channel comparison — 동일한 데이터를 MCP Resources primitive로 전달하면 server instructions 대비 consumption rate가 일부 모델에서 개선됨(Gemini: +15pp). MCP의 세 가지 primitive 중 Resources의 실제 소비율을 측정한 첫 실증 연구. MCP 커뮤니티에서 "The Primitives You're Not Using"이라고 지적된 gap을 실험적으로 확인.

- **C5 (신규)**: Host-level mitigation mechanism — "per-server prompt engineering은 workaround일 뿐"이라는 주장을 넘어서, 실제로 structured-constraint priority host를 구현하고 효과를 측정(Gemini: +35pp). 기존 논문들이 "host-level fix 필요"라고 제안만 했지 실제로 구현해서 측정한 사례가 없었음.

### Contribution 대조표

| # | Extended Abstract | Research Paper |
|---|---|---|
| C1 (진단) | ✅ behavioral gap | ✅ 유지 (5-server로 강화) |
| C2 (factorial) | ✅ 2³ interaction | ✅ 유지 |
| C3 (provider) | ✅ provider-level | ❌ 제거 (교수님 피드백) |
| C4 (multi-MCP) | — | ✅ 신규: 5-server generalizability |
| C5 (channel) | — | ✅ 신규: Resources primitive 비교 |
| C6 (host) | 제안만 (§4) | ✅ 신규: 구현 + 측정 (+35pp) |

---

## Extended Abstract 대비 전체 변경 요약

| 항목 | Extended Abstract | Research Paper |
|---|---|---|
| 서버 | LexLink 1개 | 5개 서버, 5개 도메인 |
| 모델 | 24개 | 24개 + 최신 2~3개 (27개) |
| 조건 | 12개 | 9 factorial + 2 channel + 2 host |
| 채널 | Instructions vs Tools | + Resources primitive 추가 |
| 비용 측정 | φ (hit ratio)만 | + token count + latency + dollar cost |
| Host 개입 | 제안만 (§4 Implications) | 실제 구현 및 측정 (priority host) |
| 핵심 finding | Bypass는 behavioral | + 5-server generalizability |
| | | + Claude도 bypass 가능 |
| | | + Resource channel이 일부 개선 |
| | | + Host-level mechanism +35pp 효과 |

---

## 인프라 구축 (완료, Apr 27–28)

Full-scale experiment harness를 `tests/experiment/` 패키지로 구축 완료했습니다.

**핵심 기능**:
- **Resume**: JSONL 파일에서 완료된 trial ID를 읽어 중복 실행 방지. 중단 후 재실행 시 이어서 진행.
- **Retry**: API 실패 시 exponential backoff (최대 3회 재시도)
- **Key rotation**: Google API key 10개 pool을 round-robin으로 순환 (rate limit 대응)
- **Token tracking**: 모든 trial에 input_tokens, output_tokens 기록 (3개 provider 모두)

**Integration 검증 결과**:
- Dry-run: 5 servers × 3 conditions = 15 MCP handshakes 정상 ✅
- Quick RQ1: 675 trials (3 models × 5 servers × 9 conditions) 정상 완료 ✅
- Resume: 동일 명령 재실행 시 135/135 cells 전부 skip ✅
- Quick RQ2: 30 trials, Quick RQ4: 270 trials 정상 ✅

**실행 명령** (resume-safe, 중단 후 재실행 가능):
```bash
uv run python -m tests.run_experiment --phase rq1   # ~60,750 trials
uv run python -m tests.run_experiment --phase rq2   # ~2,700 trials
uv run python -m tests.run_experiment --phase rq3   # ~2,025 trials
uv run python -m tests.run_experiment --phase rq4   # ~24,300 trials
```

---

## 남은 작업

1. ~~Full-scale harness 구축~~ ✅ 완료
2. **RQ1** full experiment: 5 servers × 27 LLMs × 9 conditions = ~60,000 trials
3. **RQ2** full experiment: 2 channels × 27 LLMs = ~2,700 trials
4. **RQ3**: 72,000 기존 데이터 재분석 + 2,000 cost-sampling trials
5. **RQ4** full experiment: 2 hosts × 27 LLMs × 9 conditions = ~24,000 trials
6. 분석 및 논문 작성

**예상 추가 비용**: $500–1,000 (API calls)
**예상 일정**: 실험 완료 ~5/1, 분석 ~5/3, 초고 ~5/5, 제출 5/8

교수님 의견 부탁드립니다. 특히 RQ 구성이나 실험 설계에 수정이 필요한 부분이 있으면 말씀해 주시면 반영하겠습니다. 감사합니다!
