from linkedin_ai_agent.graph.workflow import graph


initial_state = {
    "mode": "manual",
    "user_input": "Latest developments in Agentic AI",
}

result = graph.invoke(initial_state)

print("\nFINAL STATE:\n")

print(result)