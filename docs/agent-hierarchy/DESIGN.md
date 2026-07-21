# WM Super Agent 설계 컨텍스트 (fabrix-adk / google-adk 2.3 기반)

> 폐쇄망 반입용 정본 컨텍스트. 미확정 2건(인스턴스 공유 결과 + 복합 질의 그룹핑)이
> 다음 작업의 출발점이다. 코드 스캐폴드는 `../../wm_super_agent/` 참고.

## 환경
- 폐쇄망. on-prem Qwen3 27B, opencode 로컬 설치, 외부 검색 불가.
- fabrix-adk = google-adk 2.3 기반 사내 패키지. agent/tool/sub-agent 선언, 상태 전달,
  로깅은 google-adk 표준을 그대로 따름.
- RAG는 fabrix 고유 `build_search_tool`로만 호출: 내부 정의된 asset_id 지정 + filter를 dict로 전달.
- LiteLlm으로 내부 Qwen OpenAI-호환 엔드포인트를 래핑해 사용.

## 만들려는 것
chat 기반 WM super agent. 도메인은 market / customer / product / tax.
T2S·RAG로 데이터소스를 미리 여러 개 구축해두고, 여러 sub-agent가 중복 참조.

## 구조 결정 사항
- super agent는 **라우팅 전담** (직접 RAG 호출 안 함, 자체 tool ~0개).
- 각 도메인 sub-agent가 자기 tools에 등록된 search_tool로 **직접** RAG 호출.
- search_tool은 **카탈로그에서 한 번만 생성**하고 여러 sub-agent가 재사용
  (중복 생성 금지, asset_id 임의 생성 금지).

## RAG tool 카탈로그 (fabrix build_search_tool)
```python
# 내부 정의된 asset_id만 사용. 목록에 없는 값 금지.
market_daily_search     = build_search_tool(asset_id="<...>", filter={...})
customer_profile_search = build_search_tool(asset_id="<...>", filter={...})
product_catalog_search  = build_search_tool(asset_id="<...>", filter={...})
tax_regulation_search   = build_search_tool(asset_id="<...>", filter={...})
```
- `asset_id`: 내부 정의값만. `filter`: dict, 불필요하면 생략.
- 한 데이터소스를 여러 agent가 쓰면 위 tool 객체를 공유해 각 agent tools에 등록.

## 라우팅 규칙 (필요성 기준, 개수 제한 아님)
- 단일 도메인 질의 → 해당 agent 하나. (예: "환율 어때?" → market)
- 복합 질의 → 필요한 agent를 순서대로 조합 (아래 워크플로우).
  - 예: "내 보유 상품 중 수익률 1위" → customer → product/market → 종합
  - 예: "이 상품 세후 실수익" → product → tax → 종합
- 금지: 무관한 도메인을 "혹시 몰라서" 호출 / 같은 데이터소스를 같은 질의에 여러 agent가 각자 검색.

## 복합 질의 오케스트레이션 (google-adk 표준 클래스)
- 여러 sub-agent를 정해진 순서로 엮을 때 **SequentialAgent** 사용
  (순서를 코드로 고정, 모델이 순서 추론하지 않음).
- ParallelAgent(독립 동시 실행), LoopAgent(조건 반복)도 존재.
- 앞 agent 결과 → 뒤 agent 전달은 `output_key`로 세션 state에 저장 후 뒤 agent가 참조.
- 워크플로우는 **tool이 아니라 sub-agent로** super agent에 붙음 → super의 tool 개수는 안 늘어남.
- 워크플로우 agent는 자체 tool 없음. 기존 도메인 agent를 순서만 바꿔 재조합.

### 계층 구조
```
super_agent (chat, 라우팅 전담, tools≈[])
├── market_agent      (tools=[market_daily_search, ...])
├── customer_agent    (tools=[customer_profile_search, ...])
├── product_agent     (tools=[product_catalog_search, market_daily_search, ...])
├── tax_agent         (tools=[tax_regulation_search, ...])
├── top_holding_wf   = SequentialAgent(sub_agents=[customer_agent, product_agent])
├── after_tax_wf     = SequentialAgent(sub_agents=[product_agent, tax_agent])
└── ... (복합 WF 여러 개)
```
- 실제 병목은 tool 개수가 아니라 **super가 골라야 하는 sub-agent 선택지 개수**.
- 복합 WF가 ~10개 넘으면 라우터 계층 추가 (domain_router vs workflow_router)로 각 홉의 선택지를 좁힘.

## 자주 쓰는 질의 대응 (폐쇄망에 리스트 존재)
- 도메인별 ~50개 × 4 + 복합 ~50개.
- 단일 도메인 200개: SKILL.md에 개별 등재 불필요, 라우팅 규칙만.
- 복합 50개: orchestration 패턴으로 그룹핑 → SequentialAgent 워크플로우 N개로 수렴.
- 빈도 최상위 몇 개: 단일 tool로 감싸 모델 판단 개입 제거
  (예: `get_top_holding_by_metric(customer_id, metric)`가 내부에서 customer→product 처리).

## 미확정 (실행 확인 필요)
아래 스니펫을 폐쇄망에서 실제 실행한 결과가 계층 구조를 확정함
(LLM에게 물은 답은 근거로 쓰지 않음 — 인터프리터 출력만 신뢰).
전체 스크립트는 `../../wm_super_agent/check_instance_sharing.py`.
```python
try:
    from google.adk.agents import SequentialAgent, Agent
    shared = Agent(name="customer", model="<쓰는 모델>")
    wf1 = SequentialAgent(name="wf1", sub_agents=[shared])
    wf2 = SequentialAgent(name="wf2", sub_agents=[shared])  # 같은 인스턴스 2개 부모 공유
    print("RESULT: OK", getattr(shared, "parent_agent", "no attr"))
except Exception as e:
    print("RESULT: FAILED", repr(e))
```
- OK → 도메인 agent 4개 한 번씩만 생성, 워크플로우가 인스턴스 재사용 (가장 깔끔).
- FAILED → 팩토리 함수(`make_customer_agent()`)로 워크플로우마다 agent 복제, tool은 카탈로그에서 공유.

## 다음 단계
1. 위 인스턴스 공유 스니펫 실행 → OK/FAILED 확정.
2. 복합 50개를 orchestration 패턴으로 그룹핑 → WF 개수 도출 → 평평 vs 라우터 계층 결정.
3. 확정된 구조로 SKILL.md 완성본 작성 (도메인별로 파일 분리: tools / subagents / rag / workflows).
