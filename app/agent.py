import os
import sys

project_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

if project_root not in sys.path:
    sys.path.insert(0, project_root)

print("Project Root:", project_root)


from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import HumanMessage, SystemMessage

from app.config import MODEL_NAME, TEMPERATURE
from app.rag import ask_rag,literature_review,compare_papers

from app.tools import (
    search_web,
    calculator,
    search_arxiv,
    search_pubmed,
    read_pdf,
    summarize_pdf,
    research_rag,
    generate_literature_review,
    compare_research_papers,
    generate_research_report,
    research_citations
)

from app.memory import (
    add_message,
    get_chat_history
)


# -------------------------------------
# Gemini Model
# -------------------------------------

llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    temperature=TEMPERATURE,
)

# -------------------------------------
# Convert Gemini output to string
# -------------------------------------

def extract_text(content):
    """Extract plain text from LLM response content (handles str, list-of-dicts, or other)."""
    if isinstance(content, str):
        return content

    if isinstance(content, list):
        text = []
        for item in content:
            if isinstance(item, dict):
                # gemini-3.6-flash returns {'type': 'text', 'text': '...', ...}
                text.append(item.get("text", str(item)))
            else:
                text.append(str(item))
        return "\n".join(text)

    return str(content)
# -------------------------------------
# Register all tools
# -------------------------------------

tools = [
    search_web,
    calculator,
    search_arxiv,
    search_pubmed,
    read_pdf,
    summarize_pdf,
    research_rag,
    generate_literature_review,
    compare_research_papers,
    generate_research_report,
    research_citations
]

# Gemini with tools
agent = llm.bind_tools(tools)


# -------------------------------------
# Main Function
# -------------------------------------

def ask_agent(question: str):

    history = get_chat_history()
    history_text = ""
    for role, message in history:
        history_text += f"{role}: {message}\n"
    messages = [

        SystemMessage(
            content="""
            You are an AI Research Assistant.
            Your job is to help researchers.
            Whenever needed,automatically choose the correct tool.
            Available abilities:
            - Search the Web
            - Search ArXiv papers
            - Search PubMed papers
            - Read uploaded PDFs
            - Summarize research papers
            - Answer questions from local research papers (RAG)
            - Provide citations from the paper
            - Perform calculations
            Always use the most appropriate tool automatically.
            Always choose tools yourself.
            Do not ask the user which tool to use.
            """
        ),

        HumanMessage(
            content=f"""
            Conversation History:
            {history_text}
            User Question:
            {question}
"""
        ),
    ]
    print("="*50)
    print(messages)
    print("="*50)
    # First LLM call
    response = agent.invoke(messages)

    # -------------------------------------
    # If tool is required
    # -------------------------------------

    if response.tool_calls:

        tool_results = []

        tool_map = {
            tool.name: tool
            for tool in tools
        }

        for call in response.tool_calls:

            tool_name = call["name"]

            tool_args = call["args"]

            result = tool_map[tool_name].invoke(tool_args)

            tool_results.append(

                f"""Tool Used : {tool_name}
                Result:{result}"""
            )

        final_messages = messages + [

            response,

            HumanMessage(
                content="\n".join(tool_results)
            )
        ]

        response2 = llm.invoke(final_messages)
        final_answer = extract_text(response2.content)

    else:

        final_answer = extract_text(response.content)

    add_message("User",question)
    add_message("Assistant",final_answer)

    return final_answer