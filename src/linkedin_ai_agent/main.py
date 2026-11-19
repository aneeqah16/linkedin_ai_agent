from linkedin_ai_agent.graph.workflow import graph


initial_state = {
    "mode": "manual",
    "user_input": "How does RAG work?",
}

result = graph.invoke(initial_state)

print("\nFinal state:", result)