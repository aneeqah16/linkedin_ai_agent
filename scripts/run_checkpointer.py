from linkedin_ai_agent.graph.checkpointer import create_checkpointer


def main():
    conn, checkpointer = create_checkpointer()

    try:
        print("PostgreSQL connection successful!")
        print("LangGraph checkpoint tables initialized!")
    finally:
        conn.close()


if __name__ == "__main__":
    main()