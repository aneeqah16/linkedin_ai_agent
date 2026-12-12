from dotenv import load_dotenv
from langchain_huggingface import HuggingFaceEndpoint, ChatHuggingFace
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()
# llm = HuggingFaceEndpoint(
#     repo_id="prism-ml/Ternary-Bonsai-2.5-27B-GGUF",
#     task="text-generation",
#     max_new_tokens=256,
#     provider="auto"
# )

# model = ChatHuggingFace(llm=llm)
llm = ChatGoogleGenerativeAI(model = "gemini-3.5-flash-lite")

response = llm.invoke("What is LangGraph? Explain simply.")

print(response.content[0]["text"])