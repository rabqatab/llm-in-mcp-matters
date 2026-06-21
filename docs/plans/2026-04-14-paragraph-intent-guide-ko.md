# 문단별 저자 의도 가이드 — main.tex 수정 참조

**목적**: 교수님이 `main.tex`를 수정하시는 과정에서 각 문단이 전달하려는 핵심 메시지를 한 문장으로 확인할 수 있는 참조 문서입니다.

**작성일**: 2026-04-14

---

## 전체 관통 논지 (TL;DR)

> MCP가 같은 capability를 노출해도 client LLM이 누구냐에 따라 실제 소비 방식은 체계적으로 달라지며, 따라서 agent 검색/추천 시스템은 client model identity를 ranking signal로 일급 취급해야 한다.

---

## Abstract (`main.tex:239-246`)

72,000 trial 연구로 MCP capability 소비가 client model identity에 의해 체계적으로 shaped됨을 보이고, 이 gap이 behavioral preference임을 diagnostic으로 분리하며, provider-level 분화와 factorial 상호작용 효과를 통해 client identity가 agent discovery의 first-class 고려 대상임을 주장하는 문단.

---

## §1 Introduction (`main.tex:310-320`)

Agent search는 client가 MCP로 노출된 capability를 안정적으로 소비할 것이라고 가정해 왔는데, 세 개의 MCP 채널(Resources / Server instructions / Tool schemas)이 discoverability가 다르다는 점에 기반해 "client model identity가 capability consumption을 체계적으로 결정하는지, 행동적인지 근본적인지, instruction-level 수정으로 완화 가능한지"를 세 research question으로 제기.

---

## §2 Testbed and metric (`main.tex:325-336`)

LexLink을 testbed로 선택한 이유가 (a) binary ground truth, (b) 독립 togglable 채널, (c) server-agnostic experimental variable이라는 세 가지이며, 이 조건 위에서 EMBED rate $\phi$ = "첫 tool call이 cached 법령ID를 사용한 빈도"를 엄밀하게 정의하는 문단.

---

## §2 Models, queries, and scale (`main.tex:338-341`)

24개 모델(Claude 9 + Gemini 6 + GPT 9)을 default hyperparameter로 single-turn 호출하여, 난이도가 점증하는 5개 쿼리를 12개 조건 × 50 rounds씩 돌려 총 72,000 trial을 수집했다는 실험 규모 선언 문단.

---

## §2 Conditions (12 total) (`main.tex:343-348`)

12개 조건이 세 범주 — (i) $2^3$ factorial 8개 (B=directive, C=few-shot, D=tool-description hint), (ii) diagnostic 1개 (`no_s` = search tool 제거), (iii) resource-as-tool 3개 (R / R_ne / R_ns) — 로 나뉜다는 구조 선언 문단.

---

## §3 Finding 1 — Behavioral preference (`main.tex:447-452`)

tool 존재 자체가 behavioral bias의 trigger임을 증명하는 문단: `no_s`에서 23/24 모델이 ≥99%로 embedded data를 쓰지만 baseline에서는 9개 모델이 15% 미만으로 떨어지며, 이 EMBED rate가 모델 세대에 걸쳐 non-monotonic함 (모델 recency가 discovery의 predictor가 아님).

---

## §3 Finding 2 — Provider-level divergence (`main.tex:454-458`)

`R_ne` 조건(embedding table 제거)에서 세 provider가 분명히 다른 fallback 패턴을 보이며(Claude→lookup 9/9, Gemini→search 4/6, GPT→split 5/4) 이 provider-level 경향이 세대를 걸쳐 유지되어 선행 연구의 individual model variation 관찰을 provider 축으로 격상

---

## §3 Finding 3 — Factorial interaction effects (`main.tex:460-464`)

$2^3$ factorial 분석이 B/C/D factor의 aggregate 효과는 비슷하지만(+19.9, +19.8pp) cross-model 분산이 크고(SD≈24pp) 개별 factor가 backfire할 수 있음(GPT-5.2: base 5% → B 0% → BC 100%)을 보이며, BCD 조합이 20/24 모델에서 ≥86%를 달성한다는 것이 핵심인 문단.

---

## §4 Implications for Agent Discovery and Design (`main.tex:467-471`)

client model identity를 ranking signal로 일급 취급해야 한다는 것이 논문의 결론이며, server 개발자를 위한 네 가지 실용 지침 — (i) 항상 few-shot 포함, (ii) B+C+D 조합, (iii) floor-tier 모델 검증, (iv) instruction-level 개입을 resource-as-tool보다 선호 — 을 제공하는 문단.
