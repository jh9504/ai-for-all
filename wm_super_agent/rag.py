"""RAG search tool 카탈로그 (fabrix build_search_tool).

각 데이터소스당 tool은 여기서 '한 번만' 생성한다. 여러 sub-agent가 이 객체를
import 해서 tools 리스트에 등록한다 (중복 생성 금지).

- asset_id: 내부 카탈로그에 정의된 값만 사용. 임의 생성 금지.
- filter: dict. 불필요하면 인자 생략.

인스턴스 공유 테스트(OK/FAILED)와 무관하게, RAG tool은 여기서 공유된다.
따라서 워크플로우마다 도메인 agent를 새로 만들더라도(FAILED 분기) RAG 재구축은 발생하지 않는다.
"""

from fabrix.tools import build_search_tool  # 사내 패키지 실제 경로에 맞게 조정

# TODO(asset_id): 아래 "<...>" 를 내부 카탈로그의 실제 asset_id로 교체.
market_daily_search = build_search_tool(
    asset_id="<market_daily_asset_id>",
    # filter={...},  # 불필요하면 생략
)
customer_profile_search = build_search_tool(
    asset_id="<customer_profile_asset_id>",
)
product_catalog_search = build_search_tool(
    asset_id="<product_catalog_asset_id>",
)
tax_regulation_search = build_search_tool(
    asset_id="<tax_regulation_asset_id>",
)
