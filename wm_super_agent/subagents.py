"""도메인 sub-agents (market / customer / product / tax).

인스턴스 공유 가능 여부(미확정 — check_instance_sharing.py 결과로 확정)에 따라 사용법이 갈린다:

- 공유 OK  → 모듈 하단 싱글턴(MARKET_AGENT 등)을 워크플로우/super가 재사용.
- 공유 FAILED → make_*_agent() 팩토리로 부모마다 새 인스턴스 생성.
               RAG tool은 rag.py에서 공유되므로 RAG 재구축은 발생하지 않음.

기본 템플릿은 '팩토리'다(양쪽 분기에서 안전). 공유가 OK로 확정되면 하단 싱글턴을 쓰면 된다.
"""

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from . import rag

# TODO(model): 내부 Qwen OpenAI-호환 엔드포인트로 교체.
MODEL = LiteLlm(
    model="<qwen3-27b-openai-호환-model-id>",
    api_base="<내부 엔드포인트 URL>",
    # api_key="<필요 시>",
)


def make_market_agent() -> Agent:
    return Agent(
        name="market_agent",
        model=MODEL,
        instruction=(
            "시장/환율/시세 도메인 질의를 처리한다. "
            "RAG는 등록된 search_tool로만 조회하고, 근거 없는 값은 답하지 않는다."
        ),
        tools=[rag.market_daily_search],
        output_key="market_result",
    )


def make_customer_agent() -> Agent:
    return Agent(
        name="customer_agent",
        model=MODEL,
        instruction=(
            "고객 프로필/보유 현황 도메인 질의를 처리한다. "
            "RAG는 등록된 search_tool로만 조회한다."
        ),
        tools=[rag.customer_profile_search],
        output_key="customer_result",
    )


def make_product_agent() -> Agent:
    return Agent(
        name="product_agent",
        model=MODEL,
        instruction=(
            "상품 카탈로그/수익률 도메인 질의를 처리한다. "
            "시세가 필요하면 market_daily_search도 사용한다."
        ),
        # product 도메인은 상품 + 시세를 함께 참조 (카탈로그에서 tool 공유)
        tools=[rag.product_catalog_search, rag.market_daily_search],
        output_key="product_result",
    )


def make_tax_agent() -> Agent:
    return Agent(
        name="tax_agent",
        model=MODEL,
        instruction=(
            "세제/세후 계산 도메인 질의를 처리한다. "
            "RAG는 등록된 search_tool로만 조회한다."
        ),
        tools=[rag.tax_regulation_search],
        output_key="tax_result",
    )


# --- 공유 OK 분기용 싱글턴 -------------------------------------------------
# check_instance_sharing.py 가 RESULT: OK 이면 아래를 활성화해 재사용한다.
# (FAILED 이면 이 블록은 사용하지 말고 위 팩토리를 쓴다.)
#
# MARKET_AGENT   = make_market_agent()
# CUSTOMER_AGENT = make_customer_agent()
# PRODUCT_AGENT  = make_product_agent()
# TAX_AGENT      = make_tax_agent()
