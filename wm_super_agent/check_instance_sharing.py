"""폐쇄망 실행용: 같은 Agent 인스턴스를 두 SequentialAgent 부모가 공유 가능한지 확인.

LLM에게 물은 답은 근거로 쓰지 않는다 — 이 스크립트의 인터프리터 출력만 신뢰한다.

  RESULT: OK      → subagents 싱글턴을 워크플로우가 재사용 (도메인 agent 4개만 생성).
  RESULT: FAILED  → 팩토리(make_*_agent())로 부모마다 새 인스턴스 생성. tool은 rag.py에서 공유.
"""

try:
    from google.adk.agents import Agent, SequentialAgent

    shared = Agent(name="customer", model="<쓰는 모델>")
    wf1 = SequentialAgent(name="wf1", sub_agents=[shared])
    wf2 = SequentialAgent(name="wf2", sub_agents=[shared])  # 같은 인스턴스 2개 부모 공유
    print("RESULT: OK", getattr(shared, "parent_agent", "no attr"))
except Exception as e:  # noqa: BLE001 - 진단용, 모든 예외를 그대로 보고
    print("RESULT: FAILED", repr(e))
