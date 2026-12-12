
from langgraph.types import Command

from linkedin_ai_agent.graph.workflow import create_graph

graph, conn = create_graph()

config = {
    "configurable": {
        "thread_id": "linkedin-post-006"
    }
}

try:
    # Retrieve the previously interrupted graph state
    state = graph.get_state(config)

    print("\n========== SAVED STATE ==========")
    print("Next nodes:", state.next)

    # Resume the interrupted graph
    result = graph.invoke(
        Command(
            resume={
                "decision": "approve",
                "feedback": ""
            }
        ),
        config=config
    )

    print("\n========== RESUMED WORKFLOW ==========")
    print("Human decision:", result.get("human_decision"))
    print("Approval status:", result.get("approval_status"))

finally:
    conn.close()
