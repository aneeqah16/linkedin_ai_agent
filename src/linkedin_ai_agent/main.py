from langgraph.types import Command

from linkedin_ai_agent.graph.workflow import create_graph


graph, conn = create_graph()

config = {
    "configurable": {
        "thread_id": "linkedin-autonomous-test-002"
    }
}

# initial_state = {
#     "mode": "manual",
#     "user_input": "What I learned about Human-in-the-Loop AI workflows and why human supervision matters in agentic systems.",
# }
initial_state = {
    "mode": "autonomous",
    "user_input": "What I learned about Human-in-the-Loop AI workflows and why human supervision matters in agentic systems.",
}
try:

    # Run the graph
    result = graph.invoke(initial_state, config=config)

    # Check whether the graph paused for human approval
    while "__interrupt__" in result:

        interrupt_data = result["__interrupt__"][0].value

        print("\n========== GENERATED POST ==========")
        print(interrupt_data["post"])

        print("\n========== CRITIQUE ==========")
        print(interrupt_data["critique"])

        decision = input(
            "\nChoose: approve / revise / reject: "
        ).strip().lower()

        if decision == "approve":

            human_response = {
                "decision": "approve",
                "feedback": ""
            }

        elif decision == "revise":

            feedback = input(
                "What changes would you like?: "
            )

            human_response = {
                "decision": "revise",
                "feedback": feedback
            }

        else:

            human_response = {
                "decision": "reject",
                "feedback": ""
            }

        result = graph.invoke(
            Command(resume=human_response),
            config=config
        )      

    # Display final results
    print("\n========== FINAL POST ==========")
    print(result.get("generated_post"))

    print("\n========== CRITIQUE ==========")
    print(result.get("critique"))

    print("\n========== REVISION COUNT ==========")
    print(result.get("revision_count"))

    print("\n========== CRITIC DECISION ==========")
    print(result.get("critique", {}).get("decision"))

    print("\n========== HUMAN DECISION ==========")
    print(result.get("human_decision"))

    print("\n========== APPROVAL STATUS ==========")
    print(result.get("approval_status"))

    print("\n========== WORKFLOW STATUS ==========")
        
    print(result.get("workflow_status"))

    print("\n========== TERMINAL OUTCOME ==========")
    print(result.get("terminal_outcome"))

    print("\n========== FAILED NODE ==========")
    print(result.get("failed_node"))

    print("\n========== ERROR MESSAGE ==========")
    print(result.get("error_message"))

finally:
    conn.close()