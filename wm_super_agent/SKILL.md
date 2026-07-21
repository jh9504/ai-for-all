# WM Super Agent

chat 기반 WM 상담 super agent. 도메인: **market / customer / product / tax**.
fabrix-adk(google-adk 2.3) 기반, 폐쇄망 on-prem Qwen3 27B(LiteLlm 래핑).

> 이 SKILL.md는 **스캐폴드**다. 미확정 2건이 확정되면 완성본이 된다:
> 1. 인스턴스 공유 결과(OK/FAILED) — `check_instance_sharing.py` 실행
> 2. 복합 질의 그룹핑 → WF 개수 → flat vs 라우터 계층
>
> 전체 설계 컨텍스트: `../docs/agent-hierarchy/DESIGN.md`

## 라우팅 규칙 (super가 지키는 것)
- **단일 도메인 질의 → 도메인 agent 하나.** (예: "환율 어때?" → market_agent)
- **복합 질의 → 워크플로우 하나.**
  - "내 보유 상품 중 수익률 1위" → `top_holding_wf` (customer → product)
  - "이 상품 세후 실수익" → `after_tax_wf` (product → tax)
- 금지: 무관한 도메인을 "혹시 몰라서" 호출 / 같은 데이터소스를 같은 질의에 여러 agent가 각자 검색.

## 파일 구성
| 파일 | 역할 |
|------|------|
| `rag.py` | RAG search_tool 카탈로그. asset_id당 tool **1회만** 생성, 여러 agent가 공유. |
| `subagents.py` | 도메인 agent (make_*_agent 팩토리 + 공유 OK용 싱글턴 자리). |
| `workflows.py` | 복합 질의 `SequentialAgent` (도메인 agent 순서 재조합). |
| `super_agent.py` | 라우팅 전담 super. flat(분기 A) / 라우터 계층(분기 B) 코드 모두 포함. |
| `check_instance_sharing.py` | 인스턴스 공유 가능 여부 실측 스크립트. |

## 채워야 할 자리 (`<...>`)
- `rag.py`: 각 `asset_id` — **내부 카탈로그 정의값만**. 임의 생성 금지.
- `subagents.py`: `MODEL` 의 model id / api_base — 내부 Qwen 엔드포인트.

## 확정 절차
1. `python check_instance_sharing.py` → `RESULT:` 확인.
   - **OK** → `subagents.py` 하단 싱글턴 활성화, 워크플로우가 인스턴스 재사용.
   - **FAILED** → 기본 팩토리 유지(부모마다 새 agent, tool은 rag.py에서 공유).
2. 복합 ~50개를 orchestration 패턴으로 그룹핑 → `workflows.py`에 WF 추가.
   - WF ≲ 5 → `super_agent.py` 분기 A(flat) 유지.
   - WF ≳ 10 → 분기 B(domain_router / workflow_router)로 교체.
3. 빈도 최상위 몇 개는 단일 tool로 감싸 모델 판단 제거
   (예: `get_top_holding_by_metric(customer_id, metric)`가 내부에서 customer→product 처리).

## 오케스트레이션 메모
- 순서 고정 → `SequentialAgent` (모델이 순서 추론 안 함).
- 독립 동시 → `ParallelAgent`, 조건 반복 → `LoopAgent`.
- agent 간 결과 전달 → `output_key`로 세션 state 저장 후 뒤 agent가 참조.
- 워크플로우는 tool이 아니라 **sub-agent**로 붙음 → super의 tool 개수는 안 늘어남.
- 실제 병목은 tool 개수가 아니라 super가 골라야 하는 **sub-agent 선택지 개수**.
