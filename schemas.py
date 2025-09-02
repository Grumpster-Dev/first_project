from functions.get_files_info import get_files_info
from functions.get_file_content import get_file_content
from functions.run_python_file import run_python_file
from functions.write_file import write_file

# Define schemas for local Ollama model (assuming similar structure)
schema_get_files_info = {
    "name": "get_files_info",
    "description": "Lists files in the specified directory along with their sizes, constrained to the working directory.",
    "parameters": {
        "directory": {
            "type": "string",
            "description": "The directory to list files from, relative to the working directory. If not provided, lists files in the working directory itself."
        }
    }
}

schema_get_file_content = {
    "name": "get_file_content",
    "description": "Retrieves the content of a specified file, constrained to the working directory.",
    "parameters": {
        "file_path": {
            "type": "string",
            "description": "The path to the file relative to the working directory."
        }
    }
}

schema_run_python_file = {
    "name": "run_python_file",
    "description": "Executes a Python file in the specified directory, constrained to the working directory.",
    "parameters": {
        "working_directory": {
            "type": "string",
            "description": "The base directory to execute the file, relative to the working directory."
        },
        "file_path": {
            "type": "string",
            "description": "The path to the Python file relative to the working directory."
        }
    }
}

schema_write_file = {
    "name": "write_file",
    "description": "Writes content to a specified file, creating the file if it does not exist, constrained to the working directory.",
    "parameters": {
        "file_path": {
            "type": "string",
            "description": "The path to the file relative to the working directory."
        },
        "content": {
            "type": "string",
            "description": "The content to write to the file."
        }
    }
}

