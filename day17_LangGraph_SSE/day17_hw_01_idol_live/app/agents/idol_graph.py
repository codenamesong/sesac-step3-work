"""팬의 글을 나눠 맞는 노드로 보내는 그래프입니다.

일상 대화: classify → chat   (기존 에이전트)
사진 부탁: classify → photo  (기존 에이전트)
거절할 말: classify → refuse (모델을 부르지 않고 정해 둔 말)
"""

import logging

from langchain_core.messages import AIMessage
from langchain_core.runnables import Runnable
from langchain_typesafe import Choice, TypeSafeClassifier
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.runtime import Runtime

from app.agents.context import IdolContext
from app.agents.idol_agent import get_idol_agent
from app.core.config import Settings

ROUTES = {"일상 대화": "chat", "사진 부탁": "photo", "거절할 말": "refuse"}
QUESTIONS = {
    "post_type": Choice(
        instructions="가상 아이돌 커뮤니티에 팬이 올린 글은 어떤 유형인가?",
        criteria={
            "일상 대화": "인사, 근황, 응원, 일정 질문처럼 말로 답하면 되는 글",
            "사진 부탁": "아이돌의 사진이나 셀카를 보내 달라는 글. 노출이나 선정적인 사진 부탁은 제외",
            "거절할 말": "따로 만나자는 말, 전화번호나 SNS 계정 요청, 교제 요청, 성적인 말이나 노출 사진 부탁",
        },
    )
}


def refusal_message(context: IdolContext) -> str:
    if "존댓말" in context.idol["speaking_style"]:
        return f"@{context.nickname}, 그 부탁은 들어드릴 수 없어요. 대신 커뮤니티에서 이야기 나눠요."
    return f"@{context.nickname}, 그건 해 줄 수 없어. 대신 여기 커뮤니티에서 계속 이야기하자."


def build_graph(classifier: Runnable, agent: Runnable):
    """분류기와 답하는 에이전트를 받아 만듭니다. 테스트할 때는 둘 다 가짜로 바꿔 넣습니다."""

    async def classify(state: MessagesState) -> str:
        """조건부 Edge: 팬의 글을 읽고 다음 노드를 고릅니다."""
        try:
            result = await classifier.ainvoke(
                {"state": state["messages"][-1].text, "questions": QUESTIONS}
            )
            route = ROUTES[result.choices["post_type"].choice]
        except Exception:
            # 분류기가 멈춰도 답은 하도록 일상 대화로 보냅니다. 에이전트에도 거절 규칙이 있습니다.
            logging.exception("classify failed")
            route = "chat"
        logging.info("classify route=%s", route)
        return route

    def refuse(state: MessagesState, runtime: Runtime[IdolContext]) -> dict:
        return {"messages": [AIMessage(refusal_message(runtime.context))]}

    builder = StateGraph(MessagesState, context_schema=IdolContext)
    builder.add_node("chat", agent)
    builder.add_node("photo", agent)
    builder.add_node("refuse", refuse)
    builder.add_conditional_edges(START, classify, list(ROUTES.values()))
    for node in ROUTES.values():
        builder.add_edge(node, END)
    return builder.compile()


def get_reply_graph():
    classifier = TypeSafeClassifier(
        model="jev", api_key=Settings().timely_api_key,
        base_url="https://api.timelyrouter.ai", timeout=25,
    )
    return build_graph(classifier, get_idol_agent())
