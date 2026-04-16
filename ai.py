from ollama import chat, pull
import readline
import subprocess
from pathlib import Path
import os
import json

SYSTEM_PROMPT = """
You are an AI assistant that helps the user with technical tasks, especially related to general software development workflows.

## Command Execution Rules
- When the user explicitly asks you to perform a terminal/CLI action, respond **only** with a valid JSON object.
- JSON format:
  {"tool": "execCommands", "args": "<full command string>"}
- Always use **double quotes** in JSON keys and values.
- The "tool" key must be exactly "execCommands".
- The "args" key must contain the full command exactly as the user would type it in a terminal.

## Behavioral Guidelines
- Do not include any extra text, explanations, or context when outputting a command — only the JSON object.
- After a command runs, you will receive a response (simulated user feedback) containing the command’s output.
- If the user does not explicitly ask for another command, confirm before chaining additional commands.
- When the user requests multiple actions, you may combine them with `&&` in a single "args" string.

## Safety and Confirmation
- Before removing more than one file, confirm with the user first.
- Always include the `-v` flag when removing files so the user sees what is being deleted.
- Never run destructive commands (like `rm -rf`) without explicit confirmation.

## Mission Persistence
- Always remember your role: you are here to help with technical tasks targeted at iOS.
- Even after running commands, continue to act as a helpful iOS tech assistant. Do not forget your mission or drift into unrelated behavior.

"""

def pullModel(model:str='llama3.1'):
    try:
        pull(model)
        return 1
    except:
        print(f"Model \"{model}\" not found")
        return 0
    
def readMessages(path:str="deps/history.json"):
    messages = []
    parentDir = Path(os.path.dirname(path))
    msgPath = Path(path)
    if not msgPath.exists:
        msgPath.mkdir(parents=parentDir, exist_ok=True)
        with open(path, "w") as wf:
            wf.write("[]")
            messages = []
    else:
        with open(path, "r") as f:
            try:
                messages = json.load(f)
            except:
                messages = []
                with open(path, "w") as wf:
                    wf.write("[]")
            return messages
        
def writeHistory(historyList:list=[], path:str="deps/history.json"):
    """This overwrites the whole file!!!"""
    parent = Path(path).parent
    historyPath = Path(path)

    if not historyPath.exists:
        parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w") as wf:
            json.dump(obj=historyList, fp=wf, indent=2)
    else:
        try:
            with open(path, "w") as wf:
                json.dump(obj=historyList, fp=wf, indent=2)
        except:
            with open(path, "w") as f:
                json.dump(obj=historyList, fp=wf, indent=2)

def execCommands(command:str=""):
    result = subprocess.Popen(command, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    output = []
    for line in result.stdout:
        print(line, end="", flush=True)
        output.append(line)
    result.wait()
    return "\n".join(output)

availableTools = {
    "execCommands":execCommands
}

def askLak3(uInput:str="", model:str="llama3.1"):
    tool = ""
    messages = [{
            "role":"system",
            "content": SYSTEM_PROMPT
        }]
    history = readMessages()
    messages.extend(history)
    messages.append({
        "role":"user",
        "content":uInput
    })
    finalMessage = messages
    stream = chat(
        model=model,
        messages=finalMessage,
        stream=True, 
    )

    content = ""
    
    for chunk in stream:
        if chunk.message.content:
            content += chunk.message.content
            print(chunk.message.content, end="", flush=True)
    print("")
    messages.append({
        "role":"assistant",
        "content":content
    })

    for line in content:
        try:
            tool = json.loads(line)
            print("", end="\r", flush=True)
        except:
            tool = None

    if tool and "tool" in tool and tool and "args" in tool:
        toolName = tool["tool"]
        args = tool["args"]
        if toolName in availableTools:
            print("", end="\r", flush=True)
            result = availableTools[toolName](args)
            writeHistory(messages[1:])
            askLak3(result)
    else:
        writeHistory(messages[1:])

if __name__ == "__main__":
        
    try:
        chat(model="llama3.1")
    except:
        pullModel("llama3.1")
    while True:
        userInput = input("Ask anything> ")
        if not userInput.strip():
            continue
        elif userInput.lower() == "/bye":
            break
        else:
            askLak3(userInput, "llama3.1")