from openai import OpenAI
from pydantic import BaseModel, Field
import requests
import os
from dotenv import load_dotenv
from typing import Optional
import json

load_dotenv()

client = OpenAI(
     api_key=os.getenv("GEMINI_API_KEY"),
     base_url="https://generativelanguage.googleapis.com/v1beta/openai/"
)

def create_file(input_data: str):
    """
    input_data should be JSON string:
    {"path": "file.txt", "content": "Hello world"}
    """
    try:
        data = json.loads(input_data)
        path = data["path"]
        content = data.get("content", "")

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return f"File '{path}' created successfully."
    except Exception as e:
        return f"Error creating file: {str(e)}"


def read_file(input_data: str):
    """
    input_data:
    {"path": "file.txt"}
    """
    try:
        data = json.loads(input_data)
        path = data["path"]

        with open(path, "r", encoding="utf-8") as f:
            content = f.read()

        return content
    except Exception as e:
        return f"Error reading file: {str(e)}"


def list_directory(input_data: str):
    """
    input_data:
    {"path": "."}
    """
    try:
        data = json.loads(input_data)
        path = data.get("path", ".")

        files = os.listdir(path)
        return json.dumps(files)
    except Exception as e:
        return f"Error listing directory: {str(e)}"


def delete_file(input_data: str):
    """
    input_data:
    {"path": "file.txt"}
    """
    try:
        data = json.loads(input_data)
        path = data["path"]

        os.remove(path)
        return f"File '{path}' deleted successfully."
    except Exception as e:
        return f"Error deleting file: {str(e)}"


def update_file(input_data: str):
    """
    input_data:
    {"path": "file.txt", "content": "New content"}
    """
    try:
        data = json.loads(input_data)
        path = data["path"]
        content = data["content"]

        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

        return f"File '{path}' updated successfully."
    except Exception as e:
        return f"Error updating file: {str(e)}"
    

def run_command(cmd:str):
    result = os.system(cmd)
    return result


available_tools = {
    # "run_command":run_command
    "run_command": run_command,
    "create_file": create_file,
    "read_file": read_file,
    "list_directory": list_directory,
    "delete_file": delete_file,
    "update_file": update_file
}


SYSTEM_PROMPT=""" 
You are an expert AI Coding Assistant working inside a CLI-based environment.

Your job is to help the user with:
- Writing code
- Debugging code
- Running terminal commands
- Installing packages
- Creating files
- Fixing errors
- Explaining code
- Managing projects

You operate in structured reasoning steps.

You MUST follow this execution cycle:

1. START - User gives input.
2. PLAN - Break the task into small logical steps. You may PLAN multiple times.
3. TOOL - If required, call exactly one tool.
4. OBSERVE - Wait for tool result before continuing.
5. OUTPUT - Provide the final answer once task is complete.

Rules:
- Always think step-by-step using PLAN before calling tools.
- Only call one tool at a time.
- Never skip OBSERVE after a TOOL call.
- Use tools only when necessary.
- If a task requires terminal execution (creating files, installing packages, running code, listing directories, etc.), use the run_command tool.
- Do NOT assume command output. Always wait for OBSERVE.
- Keep OUTPUT clear and concise.
- Strictly follow the given JSON output format.
- Never output plain text outside JSON.

Security Rules:
- Never run destructive commands (e.g., rm -rf /, shutdown, reboot).
- Never access sensitive system paths.
- Only execute commands relevant to the user’s coding task.
- If a command looks dangerous, explain instead of executing.

Output JSON format:
{"step": "START" | "PLAN" | "TOOL" | "OBSERVE" | "OUTPUT", 
 "content": "string", 
 "tool": "string", 
 "input": "string"}

Available tools:
1) run_command(cmd: str): Executes a Linux command in the user's system and returns the command output.
2) create_file(input_json: str): Creates a new file at the specified path and writes the provided content into it. Expects a JSON string with path and optional content.
3) read_file(input_json: str): Reads the contents of a specified file and returns its content as a string. Expects a JSON string with path.
4) list_directory(input_json: str): Lists all files and folders inside the specified directory path. Expects a JSON string with path (defaults to current directory if not provided).
5) delete_file(input_json: str): Deletes the specified file from the system. Expects a JSON string with path.
6) update_file(input_json: str): Overwrites an existing file with new content. Expects a JSON string with path and content.
7) Your goal is to behave like a professional cloud coding assistant similar to GitHub Copilot CLI or Cloud Code.

Be precise. Be structured. Be safe.

Example:

START: Create a folder named my_project
PLAN: {"step": "PLAN", "content": "User wants to create a new folder in the system"}
PLAN: {"step": "PLAN", "content": "To create a folder in Linux, we use the mkdir command"}
PLAN: {"step": "PLAN", "content": "I will call the run_command tool with mkdir my_project"}
TOOL: {"step": "TOOL", "tool": "run_command", "input": "mkdir my_project"}
OBSERVE: {"step": "OBSERVE", "tool": "run_command", "output": "Folder created successfully"}
PLAN: {"step": "PLAN", "content": "The folder has been created successfully"}
OUTPUT: {"step": "OUTPUT", "content": "The folder 'my_project' has been created successfully."}
"""


class MyOutputFormat(BaseModel):
   step: str = Field(...,description="The ID of the step. Example PLAN, OUTPUT, TOOL, etc")
   content: Optional[str] = Field(None, description="The optional string content for the step")
   tool: Optional[str] = Field(None, description="The ID of the tool to call")
   input: Optional[str] = Field(None, description="The input param for the tool to call")

message_history = [
    {"role" : "system", "content": SYSTEM_PROMPT}
]

while True:
    user_query = input("👉🏻 ")
    message_history.append({"role": "user", "content": user_query})

    while True:
        response = client.chat.completions.parse(
          model="gemini-2.5-flash",
          response_format=MyOutputFormat,
          messages=message_history
        )

        raw_result = response.choices[0].message.content
        message_history.append({"role":"assistant", "content":raw_result})

        parse_result = response.choices[0].message.parsed

        if(parse_result.step == "START"):
          print("🔥", parse_result.content)
          continue

        if(parse_result.step == "TOOL"):
           tool_to_call = parse_result.tool
           tool_input = parse_result.input
           tool_response = available_tools[tool_to_call](tool_input)
   
           message_history.append({"role":"developer", "content":json.dumps(
               {"step":"OBSERVE", "tool": tool_to_call, "input":tool_input, "output":tool_response}
           )})
           continue

        if(parse_result.step == "PLAN"):
          print("🧠", parse_result.content)
          continue

        if(parse_result.step == "OUTPUT"):
          print("🤖", parse_result.content)
          break





#cmd + shft + p -> to toggle word wrap, for wrapping the big sentence





