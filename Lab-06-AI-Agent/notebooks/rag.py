import sys
import subprocess
import time
import sqlite3
from pathlib import Path

import pyautogui
import pygetwindow as gw

from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

# Use the RAG knowledge base built in Lab 05
sys.path.append(str(Path(__file__).resolve().parent.parent / "lab_05"))
from ingest import get_vectorstore

vectorstore = get_vectorstore()

# 1. Initialize LLM
llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0
)

LAST_QUESTION = ""


# 2. Calculator tool
@tool
def open_calculator(expression: str) -> str:
    """Open Windows Calculator and enter a mathematical expression."""

    if not any(c.isdigit() for c in LAST_QUESTION):
        return "This is not a calculation request. Do not use the calculator."

    expression = expression.replace("×", "*").replace("x", "*").replace("÷", "/")

    allowed = set("0123456789+-*/(). ")

    if not expression or not all(c in allowed for c in expression):
        return "Invalid mathematical expression."

    print("\n[EXECUTING] Opening Windows Calculator...")

    subprocess.Popen("calc.exe")
    time.sleep(5)

    windows = gw.getWindowsWithTitle("Calculator")

    if not windows:
        return "Calculator window not found."

    window = windows[0]
    window.restore()
    window.activate()

    time.sleep(2)

    pyautogui.click(window.left + 150, window.top + 100)
    pyautogui.write(expression, interval=0.3)
    pyautogui.press("enter")

    time.sleep(1)

    print("[SUCCESS] Expression entered into Calculator.")

    return f"Entered {expression} into Windows Calculator."


# 3. Long-term memory (SQLite)
conn = sqlite3.connect("memory.db", check_same_thread=False)
conn.execute("CREATE TABLE IF NOT EXISTS memories (id INTEGER PRIMARY KEY, fact TEXT)")
conn.commit()


def save_new_memory(user_input):
    """Extract a personal fact from the user's message and store it in SQLite."""
    if user_input.strip().endswith("?"):
        print("\n[MEMORY] No new information to save.")
        return

    prompt = (
        "Extract ONE personal fact about the user (name, course, hobby, preference) "
        "from the message below as a short sentence. "
        "If the message contains no personal fact, reply exactly: NONE\n\n"
        f"Message: {user_input}"
    )
    fact = llm.invoke(prompt).content.strip()

    if fact.upper().startswith("NONE") or len(fact) > 150:
        print("\n[MEMORY] No new information to save.")
        return

    if conn.execute("SELECT 1 FROM memories WHERE fact = ?", (fact,)).fetchone():
        print("\n[MEMORY] Already known.")
        return

    conn.execute("INSERT INTO memories (fact) VALUES (?)", (fact,))
    conn.commit()
    print("\n[NEW MEMORIES DETECTED]")
    print("[SAVED]", fact)


@tool
def search_student_memory(query: str) -> str:
    """Search stored information about the user, such as their name or preferences.
    Use this when the user asks about themselves or something they told you before."""
    rows = conn.execute("SELECT fact FROM memories").fetchall()
    if not rows:
        return "No matching memories found."
    return "\n".join(r[0] for r in rows)


# 4. RAG tool (university knowledge base)
@tool
def search_university_knowledge(query: str) -> str:
    """Search the university knowledge base (uploaded university PDFs such as the
    handbook) for information about degree programmes, subjects, rules and policies."""
    print(f"\n[EXECUTING] Searching university knowledge for: '{query}'...")
    docs = vectorstore.similarity_search(query, k=3)

    if not docs:
        return "No relevant information found in the university documents."

    return "\n\n".join(
        f"Source: {d.metadata.get('filename', '?')}, Page: {d.metadata.get('page', 0) + 1}\n"
        f"{d.page_content}"
        for d in docs
    )


# 5. Register tools
tools = [open_calculator, search_student_memory, search_university_knowledge]

tool_map = {t.name: t for t in tools}
agent = llm.bind_tools(tools)


# 6. System message and short-term memory
SYSTEM_PROMPT = """
You are a student AI agent with memory and access to university documents.
Call open_calculator ONLY when the user message contains numbers and a
math operation.
When the user asks about themselves or something they told you earlier,
you MUST call search_student_memory first.
When the user asks about the university, degree programmes, subjects,
rules or policies, you MUST call search_university_knowledge and answer
ONLY from its result. If the result has no answer, say you could not find it.
If the user is only telling you something about themselves,
reply politely and do NOT call any tool.
Never guess."""

messages = [SystemMessage(content=SYSTEM_PROMPT)]


# 7. Agent execution loop
def run_agent(question):
    global LAST_QUESTION
    LAST_QUESTION = question
    messages.append(HumanMessage(content=question))

    while True:

        response = agent.invoke(messages)
        messages.append(response)

        if response.tool_calls:

            for call in response.tool_calls:

                print("\n[TOOL SELECTED]", call["name"])
                print("[TOOL ARGUMENTS]", call["args"])

                result = tool_map[call["name"]].invoke(call["args"])

                print("[TOOL RESULT]", result)

                messages.append(
                    ToolMessage(content=str(result), tool_call_id=call["id"])
                )

        else:
            print("\n[SHORT-TERM MEMORY] Conversation updated.")
            return response.content


# 8. Chat interface
print("\n===================================")
print(" RAG POWERED STUDENT AI AGENT")
print(" TOOLS: Calculator | Memory Search | RAG Search")
print(" SHORT-TERM MEMORY + LONG-TERM SQLITE MEMORY")
print("===================================")
print("Type 'reset' to clear stored memories, 'exit' to quit.")

while True:

    question = input("\nYou: ")

    if question.lower() in ["exit", "quit"]:
        break

    if question.lower() == "reset":
        conn.execute("DELETE FROM memories")
        conn.commit()
        messages[:] = messages[:1]
        print("[RESET] All memories cleared.")
        continue

    save_new_memory(question)
    answer = run_agent(question)
    print("\nAgent:", answer)