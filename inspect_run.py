from linkedin_ai_agent.graph.workflow import create_graph

graph, conn = create_graph()

config = {
    "configurable": {
        "thread_id": "linkedin-autonomous-test-001"
    }
}

try:
    state = graph.get_state(config).values

    print("\nWORKFLOW STATUS:", state.get("workflow_status"))
    print("\nCRITIC:", state.get("critique"))
    print("\nVERIFICATION:", state.get("claim_verification"))
    print("\nREVISION COUNT:", state.get("revision_count"))
    print("\nERROR:", state.get("error_message"))

finally:
    conn.close()