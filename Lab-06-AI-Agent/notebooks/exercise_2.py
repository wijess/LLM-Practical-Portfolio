import subprocess 
import time         
import pyautogui  
import pygetwindow as gw 
import datetime
import platform
import glob
import os
import psutil

from langchain_ollama import ChatOllama
from langchain_core.tools import tool 
from langchain_core.messages import (
    SystemMessage,  
    HumanMessage, 
    ToolMessage 
)

from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma

embeddings = OllamaEmbeddings(
    model="qwen3-embedding:0.6b"
)

llm = ChatOllama(
    model="llama3.2:3b",
    temperature=0
)


@tool
def open_calculator(expression: str) -> str:
    """Open Windows Calculator and enter a mathematical expression."""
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

    pyautogui.click(
        window.left + 150,
        window.top + 100
    )

    pyautogui.write(expression, interval=0.3)
    pyautogui.press("enter")

    time.sleep(1)

    print("[SUCCESS] Expression entered into Calculator.")

    return f"Entered {expression} into Windows Calculator."
@tool
def get_date_time() -> str:
    """Get the current date and time."""
    return datetime.datetime.now().strftime("%A, %Y-%m-%d %H:%M:%S")


@tool
def open_notepad(text: str) -> str:
    """Open Windows Notepad and write the given text."""
    print("\n[EXECUTING] Opening Notepad...")
    subprocess.Popen("notepad.exe")
    time.sleep(3)

    windows = gw.getWindowsWithTitle("Notepad")
    if windows:
        windows[0].activate()
        time.sleep(1)

    pyautogui.write(text, interval=0.1)
    return f"Wrote '{text}' in Notepad."


@tool
def search_files(directory: str, extension: str) -> str:
    """Search for files by extension (for example pdf) inside a directory."""
    if not os.path.isdir(directory):
        return f"Directory not found: {directory}"

    ext = extension.lstrip(".")
    found = glob.glob(os.path.join(directory, "**", f"*.{ext}"), recursive=True)

    if not found:
        return "No files found."
    return "\n".join(found[:20])


@tool
def create_text_file(path: str, content: str) -> str:
    """Create a text file at the given full path with the given content."""
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return f"File created: {path}"


@tool
def get_system_info() -> str:
    """Get operating system, processor and memory information."""
    ram = round(psutil.virtual_memory().total / 1e9, 1)
    return (
        f"OS: {platform.system()} {platform.release()}, "
        f"Processor: {platform.processor()}, "
        f"RAM: {ram} GB"
    )
tools = [
    open_calculator,
    get_date_time,
    open_notepad,
    search_files,
    create_text_file,
    get_system_info,
]

tool_map = {
    tool.name: tool for tool in tools
}

agent = llm.bind_tools(tools)

def run_agent(question):

    messages = [
        SystemMessage(
            content=""" You are a desktop AI agent with these tools:
            open_calculator, get_date_time, open_notepad,
            search_files, create_text_file, get_system_info.

            Always choose the matching tool for the user's request.
            For calculations you call open_calculator.
            Never calculate or guess answers yourself.
            Pass complete and exact arguments to the tool.
            """
        ),
        HumanMessage(content=question)
    ]

    while True:

        response = agent.invoke(messages)

        messages.append(response)

        if response.tool_calls:

            for call in response.tool_calls:

                print("\n[TOOL SELECTED]", call["name"])
                print("[TOOL ARGUMENTS]", call["args"])

                selected_tool = tool_map[call["name"]]

                result = selected_tool.invoke(call["args"])

                print("[TOOL RESULT]", result)

                messages.append(
                    ToolMessage(
                        content=str(result),
                        tool_call_id=call["id"]
                    )
                )

        else:

            return response.content

print(" STUDENT AI AGENT WITH MEMORY")

while True:

    question = input("\nYou: ")

    if question.lower() in ["exit", "quit"]:
        break

    answer = run_agent(question)

    print("\nAgent:", answer)