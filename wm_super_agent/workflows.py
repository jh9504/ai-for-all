"""복합 질의 워크플로우 (SequentialAgent).

- 워크플로우는 tool이 아니라 sub-agent로 super에 붙는다 → super의 tool 개수는 안 늘어남.
- 워크플로우 자체 tool 없음. 도메인 agent를 '순서만 바꿔' 재조합.
- 앞 agent 결과는 output_key로 세션 state에 저장 → 뒤 agent가 참조.

아래는 팩토리(공유 FAILED) 기본 템플릿이다. 공유 OK로 확정되면
subagents 싱글턴(예: subagents.CUSTOMER_AGENT)으로 교체한다.

TODO(그룹핑): 복합 질의 ~50개를 orchestration 패턴으로 그룹핑한 결과에 따라
워크플로우를 추가/수정한다. 최종 WF 개수가 flat vs 라우터 계층을 가른다(super_agent.py).
"""

from google.adk.agents import SequentialAgent

from . import subagents

# "내 보유 상품 중 수익률 1위" 류: customer → product
top_holding_wf = SequentialAgent(
    name="top_holding_wf",
    sub_agents=[subagents.make_customer_agent(), subagents.make_product_agent()],
)

# "이 상품 세후 실수익" 류: product → tax
after_tax_wf = SequentialAgent(
    name="after_tax_wf",
    sub_agents=[subagents.make_product_agent(), subagents.make_tax_agent()],
)

# TODO: 그룹핑 결과로 도출된 나머지 복합 WF 추가.

ALL_WORKFLOWS = [
    top_holding_wf,
    after_tax_wf,
]
