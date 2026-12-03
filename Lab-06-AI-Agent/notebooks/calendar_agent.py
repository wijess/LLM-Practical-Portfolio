import sys
import subprocess
import time
import sqlite3
from pathlib import Path
import pyautogui
import pygetwindow as gw
import datetime

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from langchain_ollama import ChatOllama
from langchain_core.tools import tool
from langchain_core.messages import (
    SystemMessage,
    HumanMessage,
    ToolMessage
)

sys.path.append(str(Path(__file__).resolve().parent.parent / "lab_05"))
from ingest import get_vectorstore

vectorstore = get_vectorstore()

llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0
)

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

SCOPES = ["https://www.googleapis.com/auth/calendar"]
TZ = datetime.timezone(datetime.timedelta(hours=5, minutes=30))   # Asia/Colombo


def get_calendar_service():
    base = Path(__file__).resolve().parent
    token_path = base / "token.json"
    cred_path = base / "credentials.json"
    creds = None

    if token_path.exists():
        creds = Credentials.from_authorized_user_file(str(token_path), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(str(cred_path), SCOPES)
            creds = flow.run_local_server(port=0)
        token_path.write_text(creds.to_json())

    return build("calendar", "v3", credentials=creds)


@tool
def check_todays_schedule() -> str:
    """Check the user's Google Calendar and list today's events."""
    print("\n[EXECUTING] Reading today's Google Calendar events...")
    service = get_calendar_service()

    now = datetime.datetime.now(TZ)
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + datetime.timedelta(days=1)

    result = service.events().list(
        calendarId="primary",
        timeMin=start.isoformat(),
        timeMax=end.isoformat(),
        singleEvents=True,
        orderBy="startTime"
    ).execute()

    events = result.get("items", [])
    if not events:
        return "No events scheduled for today."

    return "\n".join(
        f"{e['start'].get('dateTime', e['start'].get('date'))} - {e.get('summary', '(no title)')}"
        for e in events
    )


@tool
def create_calendar_event(summary: str, start_time: str, end_time: str) -> str:
    """Create a new event in the user's Google Calendar.
    start_time and end_time must be in the format YYYY-MM-DDTHH:MM:SS (Sri Lanka time)."""
    print(f"\n[EXECUTING] Creating event '{summary}' ({start_time} to {end_time})...")
    service = get_calendar_service()

    event = {
        "summary": summary,
        "start": {"dateTime": start_time, "timeZone": "Asia/Colombo"},
        "end": {"dateTime": end_time, "timeZone": "Asia/Colombo"},
    }
    created = service.events().insert(calendarId="primary", body=event).execute()
    return f"Event created: {created.get('summary')} - {created.get('htmlLink')}"

tools = [
    open_calculator,
    search_student_memory,
    search_university_knowledge,
    check_todays_schedule,
    create_calendar_event,
]

tool_map = {t.name: t for t in tools}
agent = llm.bind_tools(tools)


TODAY = datetime.datetime.now(TZ).strftime("%A, %Y-%m-%d")

SYSTEM_PROMPT = f"""
You are a student AI agent with memory, university documents and Google Calendar.
Today's date is {TODAY}. Time zone: Asia/Colombo.
Call open_calculator ONLY when the user message contains numbers and a math operation.
When the user asks about themselves or something they told you earlier,
you MUST call search_student_memory first.
When the user asks about the university, degree programmes, subjects,
rules or policies, you MUST call search_university_knowledge and answer
ONLY from its result.
When the user asks about today's schedule or events, call check_todays_schedule.
When the user asks to add or schedule an event, call create_calendar_event
with start_time and end_time in the format YYYY-MM-DDTHH:MM:SS.
If the user is only telling you something about themselves,
reply politely and do NOT call any tool.
Never guess."""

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
            print("\n[SHORT-TERM MEMORY] Conversation updated.")
            return response.content

print(" RAG POWERED STUDENT AI AGENT")
print(" TOOLS: Calculator | Memory Search | RAG Search")
print(" SHORT-TERM MEMORY + LONG-TERM SQLITE MEMORY")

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