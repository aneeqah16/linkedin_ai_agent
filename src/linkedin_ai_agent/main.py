from linkedin_ai_agent.graph.workflow import graph
from langchain_google_genai import ChatGoogleGenerativeAI
from dotenv import load_dotenv
# load_dotenv()
# llm = ChatGoogleGenerativeAI(model = "gemini-3.5-flash-lite")

initial_state = {
    "mode": "manual",
    "user_input": "",
}


result = graph.invoke(initial_state)
# final_result = llm.invoke(result["user_input"]).content[0]["text"]

print("\nFinal state:", result)