from linkedin_ai_agent.agents.autonomous_strategist import (
    create_content_strategy
)
from dotenv import load_dotenv


def main():
    load_dotenv()

    strategy = create_content_strategy(
        "I want to write a LinkedIn post about how AI agents are changing software development."
    )

    print("\nCONTENT DIRECTION:")
    print(strategy.content_direction)

    print("\nRESEARCH QUERY:")
    print(strategy.research_query)


if __name__ == "__main__":
    main()