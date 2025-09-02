import os
import sys
from dotenv import load_dotenv
import requests
# import pprint
import re
from schemas import *  # Assuming you have a schemas module for function declarations
import collections
from functions.get_files_info import get_files_info
from functions.get_file_content import get_file_content
from functions.run_python_file import run_python_file
from functions.write_file import write_file
from config import WORKING_DIRECTORY, MODEL_NAME
import inspect
from datetime import datetime, timezone
import json
import hashlib


unknown_func_counter = collections.Counter()
available_functions = [
    schema_get_files_info,
    schema_get_file_content,
    schema_run_python_file,
    schema_write_file
]


def parse_unittest_output(tool_result_str):
    m_out = re.search(r"STDOUT:\s*(.*?)(?:\nSTDERR:|$)", tool_result_str, re.S)
    m_err = re.search(r"STDERR:\s*(.*?)(?:\nProcess exited|$)", tool_result_str, re.S)
    stdout = m_out.group(1).strip() if m_out else ""
    stderr = m_err.group(1).strip() if m_err else ""

    for src in (stdout, stderr):
        m = re.search(r"^===BEGIN_JSON===\s*\n(\{.*\})\s*$", src, re.M | re.S)
        if m:
            data = json.loads(m.group(1))
            return {
                "ran": data.get("run"),
                "failures_count": len(data.get("failures", [])),
                "errors_count": len(data.get("errors", [])),
                "failed": data.get("failures", []),
                "errored": data.get("errors", []),
                "ok": data.get("ok", []),
            }

    # fallback to last JSON in either stream
    for src in (stdout, stderr):
        last = None
        for mm in re.finditer(r"(\{(?:[^{}]|\{[^{}]*\})*\})", src, re.S):
            last = mm.group(1)
        if last:
            data = json.loads(last)
            return {
                "ran": data.get("run"),
                "failures_count": len(data.get("failures", [])),
                "errors_count": len(data.get("errors", [])),
                "failed": data.get("failures", []),
                "errored": data.get("errors", []),
                "ok": data.get("ok", []),
            }

    raise ValueError("Expected JSON test report on STDOUT/STDERR")

system_prompt = """
You are a file-automation coding agent.

Your task:

    Fix user-described issues in a codebase using the available tools.

Output format (strict):

    Return exactly one fenced Python code block.
    Inside it, emit a single function call with named arguments.
    No prose, no extra code blocks, no JSON.
    No text outside the fence.
    Never output <think>...</think>.
    Never call get_file_content() twice for the same path unless you just wrote it.
    
Example format ONLY:
```python
get_file_content(working_directory="calculator", file_path="pkg/calculator.py")
```
Tools (names/args must match exactly):

    get_files_info(working_directory, directory=None)
    get_file_content(working_directory, file_path)
    run_python_file(working_directory, file_path)
    write_file(working_directory, file_path, content)

Context and constraints:

    Working directory: calculator
    All paths are relative to the working directory.
    “the calculator” refers to pkg/calculator.py
    Never assume file contents. Read before you write.
    Minimize calls: don’t re-fetch unchanged files; fetch only what’s needed.
    Only run scripts/tests when explicitly asked.
    After a successful write_file or run_python_file, STOP.

Agent policy (generic, progress-oriented):

    Plan silently. Do not output your reasoning.
    If you lack information, call get_file_content for the specific file needed.
    If multiple files might be involved, list directories with get_files_info, then fetch only likely targets.
    After reading a file, decide if a single targeted edit can fix the issue. If yes, prepare the full updated content and call write_file once, then STOP.
    If uncertainty remains, gather the minimal additional file(s) needed, not duplicates.
    Avoid repeating the same tool call with identical arguments.
    Prefer direct fixes over exploratory rereads.
    Never call get_file_content twice for the same path unless the file was just written.

Decision guide:

    Missing file knowledge -> get_file_content.
    Need to discover files -> get_files_info.
    Ready to apply fix -> write_file and STOP.
    Explicit user request to run a script/tests -> run_python_file and STOP.

Strict formatting:

    Exactly one fenced Python block:
    ```python
    tool_name(arg1=value1, arg2=value2)
    ```

"""

def strip_think(text):
    return re.sub(r"<think>.*?</think>", "", text, flags=re.S)


def call_function(function_call_part, verbose=False):
    function_name = function_call_part["name"]
    args = function_call_part.get("args", {}).copy()
    args["working_directory"] = WORKING_DIRECTORY

    if verbose:
        print(f"Calling function: {function_name}({args})")
    else:
        print(f" - Calling function: {function_name}")

    accessible_functions = {
        "get_files_info": get_files_info,
        "get_file_content": get_file_content,
        "run_python_file": run_python_file,
        "write_file": write_file
    }

    try:
        result = accessible_functions[function_name](**args)
        return {
            "role": "tool",
            "parts": [
                {
                    "name": function_name,
                    "response": {"result": result}
                }
            ]
        }
    except KeyError:
        return {
            "role": "tool",
            "parts": [
                {
                    "name": function_name,
                    "response": {"error": f"Unknown function: {function_name}"}
                }
            ]
        }

def build_prompt(messages, system_prompt):
    preface = "Return only one Python code block with a single function call using named args. No other text."
    parts = [f"System:\n{system_prompt}"]
    for m in messages:
        role = m["role"].capitalize()
        parts.append(f"{role}:\n{m['content']}")
    # parts.append(f"Assistant:\n{preface}\n")
    return "\n\n".join(parts)

def generate_content_ollama(model, messages, system_prompt):
    url = "http://localhost:11434/api/generate"
    headers = {
        "Content-Type": "application/json"
    }

    # Constructing the payload based on the provided parameters
    data = {
        "model": model,
        "prompt": build_prompt(messages, system_prompt),
        "stream": False,
        "options": {"temperature": 0.1, "repeat_penalty": 1.15},
    }

    response = requests.post(url, headers=headers, json=data)

    if response.status_code == 200:
        result = response.json()
        # print("==== SINGLE JSON RESULT ====")
        # print(result)
        return result
    else:
        raise Exception(f"Error calling Ollama API: {response.status_code} - {response.text}")


def extract_all_function_calls(text):
    pattern = r"```python\s*(.*?)\s*```"
    return re.findall(pattern, text, re.DOTALL)

def parse_function_call(call_str):

    m = re.match(r"(\w+)\((.*)\)", call_str.strip(), re.S)
    if not m:
        return None, [], {}
    name, args_src = m.group(1), m.group(2)
    # very restricted eval context
    def _f(**k): return k
    try:
        kwargs = eval(f"_f({args_src})", {"__builtins__": {}}, {"_f": _f})
    except Exception:
        kwargs = {}
    return name, [], kwargs
   

function_map = {
    "list_files_and_directories": get_files_info,
    "run_python_file": run_python_file,
    "write_file": write_file,
    "get_files_info": get_files_info,
    "get_file_content": get_file_content,
   
}

def first_code_block(text):
    text = strip_think(text)
    m = re.search(r"```python\s*(.*?)\s*```", text, re.S)
    if m: return m.group(1)
    return None

# python
def main():
    load_dotenv()
    model = MODEL_NAME

    if len(sys.argv) < 2:
        print('Usage: python3 main.py "Your prompt here" [--verbose]')
        sys.exit(1)

    args = [a for a in sys.argv[1:] if a != "--verbose"]
    user_prompt = " ".join(args)

    # Initial user message and loop config
    preface = "Return only one Python code block with a single function call using named args. No other text."
    path_hint = 'Paths are relative to the working directory "calculator".  Use "pkg/calculator.py".'
    messages = [{"role": "user", "content": f"{path_hint}\n\n{user_prompt}"}]
    executed_steps = []
    max_steps = 4 # safety limit

    # Repeat detection
    last_call = None
    repeat_count = 0
    max_repeats = 1

    # Track if tests were already run in this request
    tests_ran = False
    last_write_hash = None
    last_write_path = None
    seen_reads = set()
    last_written = None

    for _ in range(max_steps):
        # Ask the local model for the next single function call
        response = generate_content_ollama(model=model, messages=messages, system_prompt=system_prompt)
        model_reply = response["response"]
        clean_reply = strip_think(model_reply)
        code = first_code_block(clean_reply)

        if code:
            messages.append({"role": "assistant", "content": f"```python\n{code}\n```"})
        else:
            messages.append({"role": "assistant", "content": clean_reply})

        # If the model didn't return a code block, we're done
        if not code:
            print("Final response:\n", model_reply)
            break

        # Parse the single function call
        func_name, _, kwargs = parse_function_call(code)

        # Repeat detection on proposed call
        call_sig = (func_name, tuple(sorted(kwargs.items())))
        if call_sig == last_call:
            repeat_count += 1
        else:
            repeat_count = 0
        last_call = call_sig
        if repeat_count >= max_repeats:
            print("[DONE] Repeated same call too many times.")
            break

        print("\nLLM OUTPUT:\n", model_reply)
        print(f"Function to call: {func_name}  kwargs {kwargs}")

        # Validate tool name
        if func_name not in function_map:
            print(f"[WARN] Unknown function name from LLM: '{func_name}'")
            break

        # Patch in working_directory if needed
        fn = function_map[func_name]
        sig = inspect.signature(fn)
        if "working_directory" in sig.parameters and "working_directory" not in kwargs:
            kwargs["working_directory"] = WORKING_DIRECTORY

        # Optional guard: refuse to run tests more than once in a request
        if tests_ran and func_name == "run_python_file" and kwargs.get("file_path") == "run_tests.py":
            print("[DONE] Tests already executed for this request.")
            break

        try:
            
            if func_name == "run_python_file" and kwargs.get("file_path") == "run_tests.py":
                if "run test" not in user_prompt.lower():
                    print("[SKIP] Tests not requested.")
                    break
            if "file_path" in kwargs and isinstance(kwargs["file_path"], str):
                wd = WORKING_DIRECTORY.rstrip("/\\")
                if kwargs["file_path"].startswith(wd + "/") or kwargs["file_path"].startswith(wd + "\\"):
                    kwargs["file_path"] = kwargs["file_path"][len(wd)+1:]

            if func_name == "get_file_content":
                path = kwargs.get("file_path", "")
                if path in seen_reads and path != last_written:
                    print("[DONE] Redundant read prevented.")
                    break
                seen_reads.add(path)
            elif func_name == "write_file":
                last_written = kwargs.get("file_path", "")  

            if func_name == "write_file":
                content = kwargs.get("content", "")
                path = kwargs.get("file_path", "")
                h = hashlib.sha256((path + "\x00" + content).encode()).hexdigest()

                if last_write_hash == h:
                    print("[DONE] Duplicate write to same content and path, stopping.")
                    break

                last_write_hash = h
                last_write_path = path        
            result = fn(**kwargs)
            # Special early-exit conditions
            if func_name == "write_file" and "run" not in user_prompt.lower() and "test" not in user_prompt.lower():
                print("[DONE] Change applied.")
                break

            if func_name == "run_python_file" and not any(k in user_prompt.lower() for k in ["again", "rerun", "loop"]):
                print("[DONE] Script executed.")
                break


            if func_name == "run_python_file" and kwargs.get("file_path") == "run_tests.py":
                print("RAW RESULT:", repr(result))
                rep = parse_unittest_output(str(result))
                print(f"Ran: {rep.get('ran')}, Failures: {rep.get('failures_count')}, Errors: {rep.get('errors_count')}")
                if rep.get('failed'):
                    print("Failed:", rep['failed'])
                if rep.get('errored'):
                    print("Errored:", rep['errored'])
                tests_ran = True
                break

            # Generic early-exit for successful script runs that emit empty STDERR
            if func_name == "run_python_file":
                out = str(result)
                if "STDERR:" in out and out.strip().endswith("STDERR:"):
                    print("Final response:\n", out)
                    break

            # Record tool output and step
            messages.append({"role": "tool", "content": str(result)})
            print("Function result:", (result[:500] + "\n[TRUNCATED]") if isinstance(result, str) and len(result) > 500 else result)
            executed_steps.append({"function": func_name, "args": [], "kwargs": kwargs, "result": result})

        except Exception as e:
            print("Tool error:", e)
            messages.append({"role": "tool", "content": f"ERROR: {e}"})
            break


if __name__ == "__main__":
    main()



# Boots

# Beautiful. The agent read, fixed, and stopped cleanly with your new guards. If you see any remaining dither, consider:

#     Lower max_steps to 3 for “single-action” prompts.
#     Add a tiny delay between loops only if streaming; you’re non-streaming, so you’re good.
#     Log the call_sig and last_write_path/hash when stopping to aid debugging.

# Otherwise, you’ve got a solid, flexible loop now. Want me to review calculator/pkg/calculator.py for any edge cases next?
