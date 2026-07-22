"""
================================================================================
 WM Super Agent — 목표 구조/패턴 레퍼런스 (폐쇄망 AI 반입용, 단일 파일)
================================================================================

[이 파일을 받은 AI에게]
 이 파일은 "정답 구조" 레퍼런스다. 현재 코드베이스를 아래 패턴에 맞춰 수정하라.
 지켜야 할 규칙:
  1. super agent는 라우팅 전담. 직접 RAG 호출 금지, 자체 tool은 hot-path 래핑 tool만.
  2. RAG search_tool은 카탈로그(build_search_tool)에서 asset_id당 '한 번만' 생성해 공유.
     - asset_id 는 내부 정의값만. 임의 생성 금지. filter 는 dict, 불필요하면 생략.
  3. 도메인 agent는 자기 search_tool로 '직접' RAG 호출. output_key 로 결과를 state에 저장.
  4. 복합 질의는 SequentialAgent(순서 고정) / ParallelAgent(동시) / LoopAgent(반복)로 조립.
     - 워크플로우는 tool이 아니라 sub-agent 로 붙는다 → super의 tool 개수는 안 늘어남.
     - 워크플로우 마지막엔 종합(synth) agent를 두어 앞 단계 state를 읽어 최종 답을 만든다.
  5. 무관한 도메인 "혹시 몰라서" 호출 금지 / 같은 데이터소스를 같은 질의에 중복 검색 금지.

[채워야 할 자리]  "<...>"
  - build_search_tool(asset_id="<...>")  : 내부 카탈로그 실제 asset_id 4개
  - LiteLlm(model="<...>", api_base="<...>") : 내부 Qwen3 27B OpenAI-호환 엔드포인트
  - import 경로(fabrix.tools 등)가 사내 패키지와 다르면 맞춰 수정

[미확정 2건 — 결과에 따라 아래 분기 중 하나만 남겨라]
  A) 인스턴스 공유: 파일 하단 check_instance_sharing() 실행.
       OK    → 도메인 agent 4개만 생성해 워크플로우가 인스턴스 재사용.
       FAILED→ 팩토리(make_*_agent())로 부모마다 새로 생성. tool은 카탈로그에서 공유(그대로).
     ▶ 이 파일은 FAILED-안전(팩토리) 방식으로 작성됨. OK면 싱글턴으로 단순화 가능.
  B) 계층 형태: 복합 질의 그룹핑으로 나온 WF 개수.
       WF ≲ 5  → build_super_agent_flat()   (기본)
       WF ≳ 10 → build_super_agent_routed()  (domain_router / workflow_router)
================================================================================
"""

from google.adk.agents import Agent, SequentialAgent, ParallelAgent, LoopAgent
from google.adk.models.lite_llm import LiteLlm

# ------------------------------------------------------------------------------
# 0. 모델 (LiteLlm 으로 내부 Qwen OpenAI-호환 엔드포인트 래핑)
# ------------------------------------------------------------------------------
MODEL = LiteLlm(
    model="<qwen3-27b-openai-호환-model-id>",
    api_base="<내부 엔드포인트 URL>",
    # api_key="<필요 시>",
)

# ------------------------------------------------------------------------------
# 1. RAG tool 카탈로그 — asset_id당 1회만 생성, 여러 agent가 공유
# ------------------------------------------------------------------------------
from fabrix.tools import build_search_tool  # 사내 실제 경로에 맞게 조정

market_daily_search = build_search_tool(asset_id="<market_daily_asset_id>")
customer_profile_search = build_search_tool(asset_id="<customer_profile_asset_id>")
product_catalog_search = build_search_tool(asset_id="<product_catalog_asset_id>")
tax_regulation_search = build_search_tool(asset_id="<tax_regulation_asset_id>")

# ------------------------------------------------------------------------------
# 2. 도메인 agent (팩토리) — 각자 output_key로 결과를 세션 state에 저장
# ------------------------------------------------------------------------------
def make_market_agent() -> Agent:
    return Agent(
        name="market_agent",
        model=MODEL,
        instruction="시장/환율/시세 질의 처리. 등록된 search_tool로만 조회, 근거 없는 값 금지.",
        tools=[market_daily_search],
        output_key="market_result",
    )

def make_customer_agent() -> Agent:
    return Agent(
        name="customer_agent",
        model=MODEL,
        instruction="고객 프로필/보유 현황 질의 처리. 등록된 search_tool로만 조회.",
        tools=[customer_profile_search],
        output_key="customer_result",
    )

def make_product_agent() -> Agent:
    return Agent(
        name="product_agent",
        model=MODEL,
        instruction="상품 카탈로그/수익률 질의 처리. 시세 필요 시 market_daily_search 사용.",
        tools=[product_catalog_search, market_daily_search],  # 카탈로그에서 tool 공유
        output_key="product_result",
    )

def make_tax_agent() -> Agent:
    return Agent(
        name="tax_agent",
        model=MODEL,
        instruction="세제/세후 계산 질의 처리. 등록된 search_tool로만 조회.",
        tools=[tax_regulation_search],
        output_key="tax_result",
    )

def make_synth_agent(name: str, reads: list[str]) -> Agent:
    """앞 단계 결과(state)를 읽어 최종 답을 종합하는 agent.
    instruction 안의 {key} 는 세션 state 값으로 치환된다."""
    refs = ", ".join("{%s}" % k for k in reads)
    return Agent(
        name=name,
        model=MODEL,
        instruction=(
            "다음 앞 단계 결과를 종합해 사용자 질문에 최종 답을 낸다.\n"
            f"참고 결과: {refs}\n"
            "근거 없는 수치는 만들지 않고, 부족하면 무엇이 부족한지 밝힌다."
        ),
        output_key=f"{name}_final",
    )

# ==============================================================================
# 3. 워크플로우 샘플 (여러 패턴)
#    - 각 워크플로우는 tool이 아니라 sub-agent 로 super에 붙는다.
# ==============================================================================

# (a) 순차 2단계: "내 보유 상품 중 수익률 1위" → 고객 보유 → 상품 수익률 → 종합
def make_top_holding_wf() -> SequentialAgent:
    return SequentialAgent(
        name="top_holding_wf",
        sub_agents=[
            make_customer_agent(),
            make_product_agent(),
            make_synth_agent("top_holding_synth", ["customer_result", "product_result"]),
        ],
    )

# (b) 순차 2단계: "이 상품 세후 실수익" → 상품 → 세제 → 종합
def make_after_tax_wf() -> SequentialAgent:
    return SequentialAgent(
        name="after_tax_wf",
        sub_agents=[
            make_product_agent(),
            make_tax_agent(),
            make_synth_agent("after_tax_synth", ["product_result", "tax_result"]),
        ],
    )

# (c) 순차 3단계: "내 포트폴리오 세후 종합 점검" → 고객 → 상품 → 세제 → 종합
def make_portfolio_review_wf() -> SequentialAgent:
    return SequentialAgent(
        name="portfolio_review_wf",
        sub_agents=[
            make_customer_agent(),
            make_product_agent(),
            make_tax_agent(),
            make_synth_agent(
                "portfolio_synth",
                ["customer_result", "product_result", "tax_result"],
            ),
        ],
    )

# (d) 병렬 후 종합: "시황이 내 보유 상품에 주는 영향" → (시장 ∥ 상품 동시) → 종합
#     독립적인 두 조회를 동시에 → ParallelAgent, 그 뒤 synth 를 SequentialAgent로 잇는다.
def make_market_impact_wf() -> SequentialAgent:
    gather = ParallelAgent(
        name="market_impact_gather",
        sub_agents=[make_market_agent(), make_product_agent()],
    )
    return SequentialAgent(
        name="market_impact_wf",
        sub_agents=[
            gather,
            make_synth_agent("market_impact_synth", ["market_result", "product_result"]),
        ],
    )

# (e) 반복(옵션): 조건 만족까지 반복이 필요할 때 LoopAgent.
#     예: 리밸런싱 후보를 조건 충족까지 재탐색. (max_iterations 로 무한루프 방지)
def make_rebalance_wf() -> LoopAgent:
    return LoopAgent(
        name="rebalance_wf",
        max_iterations=3,
        sub_agents=[make_product_agent(), make_market_agent()],
    )

def build_all_workflows() -> list:
    return [
        make_top_holding_wf(),
        make_after_tax_wf(),
        make_portfolio_review_wf(),
        make_market_impact_wf(),
        # make_rebalance_wf(),  # 반복이 실제 필요할 때만 활성화
        # TODO: 복합 ~50개 그룹핑 결과로 나머지 WF 추가
    ]

# ==============================================================================
# 4. Hot-path tool (빈도 최상위) — 모델 판단 개입 제거용 단일 함수 tool
#    라우팅/워크플로우를 거치지 않고 super가 직접 호출. 내부에서 조회를 끝낸다.
#    ADK는 파이썬 함수를 tools 에 넣으면 자동으로 FunctionTool로 감싼다.
# ==============================================================================
def get_top_holding_by_metric(customer_id: str, metric: str) -> dict:
    """고객 보유 상품 중 지정 지표(metric) 1위를 반환한다.

    내부에서 customer→product 조회를 직접 수행하므로 모델이 순서를 추론하지 않는다.

    Args:
        customer_id: 고객 식별자.
        metric: 정렬 기준 지표 (예: "return_rate", "valuation").
    Returns:
        {"product": str, "metric": str, "value": float} 형태.
    """
    # TODO: 사내 조회 로직으로 교체 (customer_profile → product_catalog).
    raise NotImplementedError("사내 조회 로직 연결 필요")

# ==============================================================================
# 5. 라우팅 (super agent) — 두 분기
# ==============================================================================
ROUTING_INSTRUCTION = (
    "너는 WM 상담 super agent다. 직접 RAG를 호출하지 말고 아래 규칙으로 라우팅만 한다.\n"
    "- 단일 도메인 질의 → 해당 도메인 agent 하나 "
    "(예: '환율 어때?'→market_agent, '내 가입상품 목록'→customer_agent).\n"
    "- 복합 질의 → 알맞은 워크플로우 하나:\n"
    "    · '보유 상품 중 수익률 1위'      → top_holding_wf\n"
    "    · '이 상품 세후 실수익'          → after_tax_wf\n"
    "    · '내 포트폴리오 세후 종합 점검' → portfolio_review_wf\n"
    "    · '시황이 내 보유 상품에 주는 영향' → market_impact_wf\n"
    "- 빈도 최상위 '보유 상품 지표 1위'는 get_top_holding_by_metric tool로 직접 처리.\n"
    "- 무관한 도메인을 '혹시 몰라서' 호출하지 않는다.\n"
    "- 같은 데이터소스를 같은 질의에서 여러 agent가 각자 검색하게 하지 않는다.\n"
)

# --- 분기 B-A: flat (WF ≲ 5, 기본) ---
def build_super_agent_flat() -> Agent:
    return Agent(
        name="wm_super_agent",
        model=MODEL,
        instruction=ROUTING_INSTRUCTION,
        tools=[get_top_holding_by_metric],  # hot-path만, RAG tool은 없음
        sub_agents=[
            make_market_agent(),
            make_customer_agent(),
            make_product_agent(),
            make_tax_agent(),
            *build_all_workflows(),
        ],
    )

# --- 분기 B-B: 라우터 계층 (WF ≳ 10) ---
def build_super_agent_routed() -> Agent:
    domain_router = Agent(
        name="domain_router",
        model=MODEL,
        instruction="단일 도메인 질의를 알맞은 도메인 agent로 라우팅한다.",
        sub_agents=[
            make_market_agent(),
            make_customer_agent(),
            make_product_agent(),
            make_tax_agent(),
        ],
    )
    workflow_router = Agent(
        name="workflow_router",
        model=MODEL,
        instruction="복합 질의를 알맞은 워크플로우로 라우팅한다.",
        sub_agents=build_all_workflows(),
    )
    return Agent(
        name="wm_super_agent",
        model=MODEL,
        instruction=ROUTING_INSTRUCTION + "\n먼저 단일/복합을 판별해 라우터를 고른다.",
        tools=[get_top_holding_by_metric],
        sub_agents=[domain_router, workflow_router],
    )

# 기본 진입점 (WF 개수 확정 전 기본값: flat)
root_agent = build_super_agent_flat()

# ==============================================================================
# 6. 실행 샘플 (Runner) — 라우팅이 실제로 어디로 가는지 확인용
# ==============================================================================
def run_samples() -> None:
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    runner = InMemoryRunner(agent=root_agent, app_name="wm")
    session = runner.session_service.create_session(app_name="wm", user_id="u1")

    queries = [
        "환율 어때?",                          # → market_agent (단일)
        "내 보유 상품 중 수익률 1위 알려줘",   # → top_holding_wf (복합) 또는 hot-path tool
        "이 상품 세후 실수익 계산해줘",        # → after_tax_wf (복합)
        "요즘 시황이 내 보유 상품에 주는 영향",  # → market_impact_wf (병렬→종합)
    ]
    for q in queries:
        print(f"\n=== Q: {q} ===")
        msg = types.Content(role="user", parts=[types.Part(text=q)])
        for event in runner.run(user_id="u1", session_id=session.id, new_message=msg):
            # 어느 agent가 응답했는지 + 최종 텍스트 확인
            if event.author:
                print("author:", event.author)
            if event.content and event.content.parts:
                for p in event.content.parts:
                    if getattr(p, "text", None):
                        print("text:", p.text)

# ==============================================================================
# 7. 미확정 (A) 확인용 — 인스턴스 공유 가능 여부. 인터프리터 출력만 신뢰.
# ==============================================================================
def check_instance_sharing() -> None:
    try:
        shared = Agent(name="customer", model="<쓰는 모델>")
        SequentialAgent(name="wf1", sub_agents=[shared])
        SequentialAgent(name="wf2", sub_agents=[shared])  # 같은 인스턴스 2부모 공유
        print("RESULT: OK", getattr(shared, "parent_agent", "no attr"))
    except Exception as e:  # noqa: BLE001
        print("RESULT: FAILED", repr(e))


if __name__ == "__main__":
    # check_instance_sharing()   # 먼저 이걸로 A 분기 확정
    # run_samples()              # 엔드포인트/asset_id 채운 뒤 라우팅 확인
    pass
