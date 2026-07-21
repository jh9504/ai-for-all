# 계층 라우팅 설계 메모 (google-adk)

> 이 문서는 super agent / 도메인 agent / 워크플로우 agent 계층 설계에서
> **지금까지 확정된 결정**과 **아직 열려 있는 두 개의 결정**을 기록한 메모다.
> 두 미결정 항목이 채워지면 이 문서를 실제 코드까지 포함한 SKILL.md 완성본으로 확장한다.

---

## 1. 핵심 원칙

**워크플로우는 tool이 아니라 sub-agent로 붙는다.**

google-adk에서 `SequentialAgent`도 하나의 `Agent`다. 따라서 워크플로우(예: `top_holding_wf`)는
super agent 입장에서 tool이 아니라 **또 하나의 sub-agent**로 등록된다.

- 워크플로우를 agent로 조립하면 super agent의 tool 개수는 **늘지 않는다**.
- 도메인 agent 4개를 만들어 두면, 워크플로우는 그 agent들을 **순서만 바꿔 재조합**할 뿐
  자기만의 `search_tool`을 새로 갖지 않는다.
- 따라서 "tool이 너무 많아지지 않나" 하는 걱정은 이 조립 방식에서는 애초에 발생하지 않는다.

---

## 2. 계층 구조 (확정된 형태)

```
super_agent (chat, 라우팅 전담)
├── sub_agents:
│   ├── market_agent      ← 단일 도메인 (tools: market search_tool들)
│   ├── customer_agent    ← 단일 도메인 (tools: customer search_tool들)
│   ├── product_agent     ← 단일 도메인 (tools: product search_tool들)
│   ├── tax_agent         ← 단일 도메인 (tools: tax search_tool들)
│   ├── top_holding_wf    (SequentialAgent, tool 없음)
│   │     └── sub_agents: [customer_agent, product_agent]
│   ├── after_tax_wf      (SequentialAgent, tool 없음)
│   │     └── sub_agents: [product_agent, tax_agent]
│   └── ... (복합 WF 5~10개)
└── tools: []   ← super는 라우팅만, RAG tool은 갖지 않음
```

계층별 역할:

| 계층 | tools | sub_agents | 역할 |
|------|-------|-----------|------|
| **super_agent** | 거의 0 (라우팅 전담) | 도메인 4 + 워크플로우 N | 질의를 어느 하위로 보낼지 라우팅만 |
| **도메인 agent** (market 등) | 자기 도메인 search_tool | 없음 | 실제 RAG 호출 지점 |
| **워크플로우 agent** (SequentialAgent) | 없음 | 기존 도메인 agent들 재조합 | 도메인 agent를 순서만 바꿔 재사용 |

---

## 3. 진짜 병목: tool 개수가 아니라 "라우팅 선택지 개수"

부담은 tool 개수가 아니라 **super_agent가 골라야 하는 sub-agent 선택지 개수**다.

- 워크플로우 10개 + 도메인 4개 = 14개 중에서 27B 모델이 "이 질의엔 top_holding_wf"를
  정확히 골라야 한다.
- 선택지가 많아지면 라우팅 정확도가 떨어진다. **이게 실제 병목이다.**

### 대안: 라우터 계층을 한 단계 더

```
super_agent
├── domain_router   (도메인 단일 질의 담당)
│   └── market / customer / product / tax
└── workflow_router (복합 질의 담당)
    └── top_holding_wf / after_tax_wf / ...
```

- super가 먼저 "단일이냐 복합이냐"만 가르고, 그 아래에서 세부 선택을 하게 하면
  각 라우팅 단계의 선택지가 줄어 27B가 훨씬 안정적으로 고른다.
- **트레이드오프:** 계층이 깊어지면 지연(latency)이 늘어난다.

---

## 4. 결정 규칙 (자동 판정)

판단 축은 두 개다: **(a) 워크플로우를 super의 sub-agent로 평평하게 붙일지 vs
(b) 라우터 계층을 둬서 묶을지.**

```
복합 50개를 orchestration 패턴으로 그룹핑
        │
        ├─ 나온 WF 개수 ≤ 5   → super에 평평하게 (flat)   ← 27B가 감당 가능
        └─ 나온 WF 개수 > 10  → 라우터 계층 (domain_router / workflow_router)
```

- 5~10 사이는 지연 허용치와 라우팅 정확도 실측으로 판단.
- **이 그룹핑 결과가 계층 구조를 자동으로 확정한다.**

---

## 5. 아직 열려 있는 결정 (BLOCKER)

SKILL.md 코드 완성본을 만들기 전에 반드시 채워야 하는 두 항목:

### (1) 복합 50개의 WF 그룹핑 결과
- 복합 질의 50개가 orchestration 패턴 기준으로 **몇 개의 WF로 수렴하는지** 아직 미확인.
- 이 숫자가 §4의 flat vs 계층 결정을 가른다.

### (2) 같은 도메인 agent 인스턴스의 다중 부모 공유 가능 여부
- google-adk는 **버전에 따라 parent 소유권 문제로 한 agent 인스턴스가
  두 부모(SequentialAgent)의 sub_agent로 못 붙는 경우**가 있다.
- 폐쇄망에서 **한 인스턴스를 두 SequentialAgent에 넣고 에러가 나는지** 실측 필요.
- **막히면:** 워크플로우마다 도메인 agent를 새로 생성해야 하고,
  그에 따라 tool 공유 전략도 함께 조정해야 한다.

> 위 두 결과가 나오면 이 문서를 실제 코드(agent 정의, sub_agents 배선,
> tool 공유 방식)까지 채운 SKILL.md 완성본으로 확장한다.
