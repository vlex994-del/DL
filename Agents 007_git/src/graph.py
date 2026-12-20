from langgraph.graph import END, START, StateGraph

from .config import Cfg
from .state import State

STEPS = ["planner", "quest", "ask", "answer", "evaluate", "explain",
         "advance", "replan", "exam", "finish"]


def build(nodes: dict):
    """Собрать граф из узлов, которые вернул make_nodes."""
    g = StateGraph(State)
    for name in STEPS:
        g.add_node(name, nodes[name])

    # прямые стрелки
    g.add_edge(START, "planner")
    g.add_edge("planner", "quest")
    g.add_edge("quest", "ask")
    g.add_edge("ask", "answer")
    g.add_edge("answer", "evaluate")
    g.add_edge("explain", "ask")      # после объяснения: новый вопрос по той же теме
    g.add_edge("exam", "finish")      # итоговый билет, затем завершение
    g.add_edge("finish", END)

    # развилки: куда идти, решает роутер
    g.add_conditional_edges("evaluate", nodes["after_eval"],
                            ["advance", "explain", "finish"])
    g.add_conditional_edges("advance", nodes["after_adv"],
                            ["quest", "replan", "exam", "finish"])
    g.add_conditional_edges("replan", nodes["after_replan"],
                            ["quest", "exam", "finish"])
    return g.compile()


def run(app, cfg: Cfg) -> State:
    """Запустить граф. recursion_limit берётся с запасом выше max_iters."""
    s0 = {"level": cfg.student.level, "manual": cfg.student.manual, "log": []}
    return app.invoke(s0, config={"recursion_limit": cfg.rules.rec_limit})