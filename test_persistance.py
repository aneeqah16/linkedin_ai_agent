from linkedin_ai_agent.graph.workflow import create_graph


def main():
    graph, conn = create_graph()

    config = {
        "configurable": {
            "thread_id": "linkedin-post-005"
        }
    }

    initial_state = {
        "mode": "manual",
        "user_input": "Latest developments in Agentic AI",
    }

    try:
        result = graph.invoke(initial_state, config=config)

        if "__interrupt__" in result:
            print("\nGraph successfully paused!")
            print("Thread ID:", config["configurable"]["thread_id"])

    finally:
        conn.close()


if __name__ == "__main__":
    main()