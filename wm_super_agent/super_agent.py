"""WM Super Agent 배선.

super는 라우팅 전담(tools≈[]). 도메인 agent와 워크플로우를 sub_agents로 가진다.

계층 형태는 미확정 — 복합 WF 개수(workflows.py 그룹핑 결과)로 확정한다:
  - WF ≲ 5   → 분기 A: flat (super 아래 도메인 4 + WF 직접)
  - WF ≳ 10  → 분기 B: 라우터 계층 (domain_router / workflow_router)

기본은 분기 A(flat). 아래 라우팅 instruction은 두 분기 공통 골격이다.
"""

from google.adk.agents import Agent

from . import subagents, workflows

ROUTING_INSTRUCTION = (
    "너는 WM 상담 super agent다. 직접 RAG를 호출하지 말고, 아래 규칙으로 하위 agent에 라우팅만 한다.\n"
    "- 단일 도메인 질의는 해당 도메인 agent 하나로 보낸다 (예: '환율 어때?' → market_agent).\n"
    "- 복합 질의는 해당 워크플로우로 보낸다 "
    "(예: '내 보유 상품 중 수익률 1위' → top_holding_wf, '이 상품 세후 실수익' → after_tax_wf).\n"
    "- 무관한 도메인을 '혹시 몰라서' 호출하지 않는다.\n"
    "- 같은 데이터소스를 같은 질의에서 여러 agent가 각자 검색하게 하지 않는다.\n"
)


# === 분기 A: flat (기본, WF ≲ 5) ===========================================
super_agent = Agent(
    name="wm_super_agent",
    model=subagents.MODEL,
    instruction=ROUTING_INSTRUCTION,
    tools=[],  # super는 라우팅 전담
    sub_agents=[
        subagents.make_market_agent(),
        subagents.make_customer_agent(),
        subagents.make_product_agent(),
        subagents.make_tax_agent(),
        *workflows.ALL_WORKFLOWS,
    ],
)


# === 분기 B: 라우터 계층 (WF ≳ 10) =========================================
# WF가 많아져 super의 sub-agent 선택지가 라우팅 정확도를 떨어뜨리면 아래로 교체.
#
# domain_router = Agent(
#     name="domain_router",
#     model=subagents.MODEL,
#     instruction="단일 도메인 질의를 해당 도메인 agent로 라우팅한다.",
#     sub_agents=[
#         subagents.make_market_agent(),
#         subagents.make_customer_agent(),
#         subagents.make_product_agent(),
#         subagents.make_tax_agent(),
#     ],
# )
# workflow_router = Agent(
#     name="workflow_router",
#     model=subagents.MODEL,
#     instruction="복합 질의를 적절한 워크플로우로 라우팅한다.",
#     sub_agents=workflows.ALL_WORKFLOWS,
# )
# super_agent = Agent(
#     name="wm_super_agent",
#     model=subagents.MODEL,
#     instruction=ROUTING_INSTRUCTION + "\n먼저 단일/복합을 판별해 라우터를 고른다.",
#     tools=[],
#     sub_agents=[domain_router, workflow_router],
# )
