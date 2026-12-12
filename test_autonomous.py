from linkedin_ai_agent.graph.workflow import create_graph

graph, conn = create_graph()

config = {
    "configurable": {
        "thread_id": "autonomous-test-001"
    }
}

initial_state = {
    "mode": "autonomous",
    "user_input": (
        "Write a LinkedIn post about how AI agents "
        "are changing software development."
    )
}

try:
    result = graph.invoke(initial_state, config=config)

    print("\n" + "=" * 50)
    print("AUTONOMOUS WORKFLOW RESULT")
    print("=" * 50)

    print("\nCONTENT DIRECTION:")
    print(result.get("content_direction"))

    print("\nRESEARCH QUERY:")
    print(result.get("research_query"))

    print("\nGENERATED POST:")
    print(result.get("generated_post"))

    print("\nCRITIQUE:")
    print(result.get("critique"))

    print("\nREVISION COUNT:")
    print(result.get("revision_count"))

finally:
    conn.close()