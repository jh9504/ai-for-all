# FunctionTool vs AgentTool (google-adk / fabrix-adk 2.3)

> **[이 문서를 받은 AI에게]**
> 이 문서는 도구(tool) 설계 판단 기준이다. 아래 규칙을 읽고 현재 WM super agent 코드가
> 각 도구를 **올바른 종류**로 붙였는지 점검·수정하라. 특히 "sub_agent(위임) vs AgentTool(호출-반환)"
> 구분을 틀리면 제어 흐름이 통째로 어긋난다. 임의로 AgentTool을 남발하지 말고, 아래 결정 규칙을 따르라.

---

## 0. 한 줄 요약

- **FunctionTool** = 파이썬 **함수**를 tool로 감쌈. **안에 LLM 없음(결정적 코드).**
- **AgentTool** = **Agent 하나**를 tool로 감쌈. **안에 LLM 있음(자기 판단으로 한 번 돎).**
- 그리고 이 둘과 별개로 **sub_agent** = agent를 **하위로 등록해 제어권을 넘김(위임/transfer)**.

세 가지는 "누가 LLM을 갖는가"와 "제어권이 돌아오는가"로 갈린다.

---

## 1. FunctionTool

파이썬 콜러블을 tool로 감싼 것. 내부에 LLM이 없고, 호출되면 코드가 결정적으로 실행된다.

```python
from google.adk.tools import FunctionTool  # 경로는 2.3에서 확인

def get_top_holding_by_metric(customer_id: str, metric: str) -> dict:
    """고객 보유 상품 중 지정 지표 1위를 반환한다.
    Args:
        customer_id: 고객 식별자.
        metric: 정렬 기준 (예: "return_rate").
    Returns:
        {"product": str, "value": float}
    """
    ...

# 방법 1) 함수를 그대로 tools 에 넣으면 ADK가 자동으로 FunctionTool로 래핑
agent = Agent(..., tools=[get_top_holding_by_metric])
# 방법 2) 명시적 래핑
agent = Agent(..., tools=[FunctionTool(func=get_top_holding_by_metric)])
```

특징
- LLM이 "이 tool을 이 인자로 부르자"까지만 판단 → **실행은 코드**, 결과(dict 권장) 반환.
- docstring / 타입힌트가 그대로 tool 스키마가 된다. **설명을 명확히 써야** 모델이 올바르게 부른다.
- 결과가 결정적이고 재현 가능. 모델의 창의적 판단이 끼어들지 않는다.
- fabrix `build_search_tool(asset_id=...)`도 사실상 이 계열(호출→RAG 조회→결과 반환).

**쓰는 곳**: RAG 조회, 계산, 조회 API, 그리고 **빈도 최상위 질의를 코드로 감싸 모델 판단을 제거**하는 hot-path.

---

## 2. AgentTool

Agent를 통째로 tool로 감싼 것. 내부에 LLM이 있어, 호출되면 그 agent가 자기 instruction·tools·모델로 한 번 돌고 **최종 답을 호출자에게 반환**한다.

```python
from google.adk.tools.agent_tool import AgentTool  # 경로는 2.3에서 확인

orchestrator = Agent(
    name="wm_orchestrator",
    model=MODEL,
    instruction="필요한 도메인 도구를 골라 호출하고, 받은 결과를 종합해 최종 답을 만든다.",
    tools=[
        AgentTool(agent=make_market_agent()),
        AgentTool(agent=make_product_agent()),
    ],
)
```

특징
- 호출되면 **감싼 agent가 자기 LLM으로 한 번 실행** → 그 결과가 호출자에게 **값으로 돌아옴**.
- 호출한 부모는 **제어권을 유지**한 채, 받은 값으로 계속 추론/합성한다.
- 즉 "다른 agent를 함수처럼 부르고 결과를 받아 **내가 이어감**".
- 결과는 자동으로 state(output_key)에도 저장 가능.

**쓰는 곳**: 하나의 오케스트레이터가 **여러 하위 agent를 상황 봐가며 호출**하고, 그 결과들을 **자기가 종합**해야 할 때.

---

## 3. 핵심 구분표 — FunctionTool vs AgentTool vs sub_agent

| | FunctionTool | AgentTool | sub_agent (라우팅/transfer) |
|---|---|---|---|
| 내부에 LLM | ❌ 코드만 | ✅ agent의 LLM | ✅ agent의 LLM |
| 등록 위치 | `tools=[...]` | `tools=[...]` | `sub_agents=[...]` |
| 호출 방식 | 함수 호출 | 함수처럼 agent 호출 | 제어권 **이관**(transfer_to_agent) |
| 제어권 | 부모가 유지 | **부모가 유지** | **자식에게 넘어감** |
| 결과 이후 | 부모가 이어감 | **부모가 받아 이어감/합성** | 자식이 대화를 마무리 |
| 비유 | 계산기 | "이거 계산해서 **나한테 줘**"(하청) | "이 건 **너가 맡아**"(담당 이관) |

> 가장 헷갈리는 지점: **AgentTool vs sub_agent**. 둘 다 agent를 재사용하지만,
> AgentTool은 **호출-반환**(부모가 종합), sub_agent는 **위임**(자식이 마무리)이다.

---

## 4. 결정 규칙 (이 순서로 판단)

1. **결정적 코드로 끝나는가?** (조회/계산/RAG/hot-path)
   → **FunctionTool**. (함수를 tools에 그대로 넣기)

2. **다른 agent에게 이 건을 통째로 맡기고 부모는 손 떼도 되는가?** (단일 도메인 라우팅)
   → **sub_agent**. (super의 라우팅이 여기)

3. **여러 agent의 답을 부모가 받아서 직접 종합해야 하는가? 그리고 호출 순서가 질의마다 유동적인가?**
   → **AgentTool**.

4. **순서가 고정된 복합 질의인가?** (customer→product→종합처럼 정해진 순서)
   → AgentTool 대신 **SequentialAgent + output_key**. (순서를 코드로 고정, 모델이 순서 추론 안 함)

---

## 5. 우리 WM 구조에 대입

| 위치 | 현재/권장 | 이유 |
|---|---|---|
| 도메인 RAG 조회 | **FunctionTool** (`build_search_tool`) | 결정적 조회 |
| hot-path (`get_top_holding_by_metric`) | **FunctionTool** | 빈도 최상위, 모델 판단 제거 |
| super → 도메인/워크플로우 | **sub_agent** (라우팅) | 단일 건은 담당 agent에 위임이 자연스러움 |
| 복합 질의(순서 고정) | **SequentialAgent** | 27B가 순서를 추론하지 않게 코드로 고정 |
| 병렬 조회 | **ParallelAgent** | 독립 조회 동시 실행 |
| 오케스트레이터가 유동적으로 여러 도메인 호출·종합 | **AgentTool** | 부모가 제어권 쥐고 종합해야 할 때만 |

---

## 6. 폐쇄망 27B 관점 권고

- 순서가 정해진 복합 질의는 **SequentialAgent가 AgentTool보다 안정적**이다.
  AgentTool은 "누굴 언제 부를지"를 모델에게 맡기므로, 27B에서는 호출 누락/순서 오류 위험이 커진다.
- 따라서 **AgentTool은 순서가 질의마다 유동적인 소수 케이스에만** 쓰고, 대부분은 sub_agent 라우팅 + SequentialAgent로 간다.
- hot-path는 무조건 **FunctionTool**로 감싸 모델 개입을 없앤다(빈도 최상위 질의).

---

## 7. 반영 지시 (받은 AI가 할 일)

1. 현재 코드에서 `tools=[...]`에 들어간 항목이 **결정적 코드면 FunctionTool 계열**이 맞는지 확인.
   함수를 그대로 넣었으면 자동 래핑되므로 OK. 굳이 `FunctionTool(...)`로 바꿀 필요 없음.
2. `sub_agents`에 넣은 것과 `tools`(AgentTool)에 넣은 것을 혼동하지 않았는지 확인.
   - super의 도메인/워크플로우는 **sub_agents**여야 한다(위임/라우팅).
   - 만약 "부모가 결과를 받아 종합"하는 오케스트레이터를 새로 만든다면 그때만 **AgentTool**.
3. 순서가 고정된 복합 질의를 AgentTool로 구현했다면 **SequentialAgent로 바꿔라**(27B 안정성).
4. `AgentTool` / `FunctionTool` import 경로가 2.3에서 다르면 실제 시그니처로 바로잡아라.
5. 바꾼 뒤, 각 tool/agent가 위 §4 결정 규칙 중 어디에 해당하는지 주석 한 줄로 남겨라.
