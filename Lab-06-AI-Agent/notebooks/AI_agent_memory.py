import subprocess
import time
import pyautogui
import pygetwindow as gw
import sqlite3

from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

# 1. Initialize LLM
llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0
)

# Choose the mode at start-up
MEMORY_ENABLED = input("Run with memory? (y/n): ").strip().lower() == "y"
LAST_QUESTION = ""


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


if MEMORY_ENABLED:
    tools = [open_calculator, search_student_memory]
else:
    tools = [open_calculator]

tool_map = {t.name: t for t in tools}
agent = llm.bind_tools(tools)

if MEMORY_ENABLED:
    SYSTEM_PROMPT = """
    You are a student AI agent with memory.
    Call open_calculator ONLY when the user message contains numbers and a
    math operation. For any other message, do NOT call open_calculator.
    When the user asks about themselves or something they told you earlier
    (for example their name), you MUST call search_student_memory first.
    If the user is only telling you something about themselves,
    reply politely (for example "Nice to meet you, <name>!")
    and do NOT call any tool.
    Never guess personal information."""
else:
    SYSTEM_PROMPT = """
    You are a student AI agent with NO memory of earlier messages.
    Call open_calculator ONLY when the user message contains numbers and a
    math operation. For any other message, do NOT call open_calculator.
    If the user tells you something about themselves, reply politely
    (for example "Nice to meet you, <name>!").
    If the user asks about personal information that is not in the
    current message, say that you do not know it.
    Never guess personal information."""

messages = [SystemMessage(content=SYSTEM_PROMPT)]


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
            if MEMORY_ENABLED:
                print("\n[SHORT-TERM MEMORY] Conversation updated.")
            return response.content


print(" INTELLIGENT STUDENT AI AGENT")
if MEMORY_ENABLED:
    print(" MODE: WITH MEMORY")
    print(" SHORT-TERM MEMORY")
    print(" LONG-TERM SQLITE MEMORY")
else:
    print(" MODE: WITHOUT MEMORY")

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

    if MEMORY_ENABLED:
        save_new_memory(question)
    else:
        messages[:] = messages[:1]  

    answer = run_agent(question)
    print("\nAgent:", answer)