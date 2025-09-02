import subprocess
import os


def run_python_file(working_directory, file_path):
    """
    Execute a Python file in the specified directory.

    Args:
        working_directory (str): The base directory to execute the file.
        file_path (str): The path to the Python file relative to the working directory.

    Returns:
        str: The output of the executed file or an error message if the operation fails.
    """


    absolute_file_path = os.path.normpath(os.path.join(os.path.abspath(working_directory), file_path))

    if not absolute_file_path.startswith(os.path.abspath(working_directory)):
        return f'Error: Cannot execute "{file_path}" as it is outside the permitted working directory'

    if not os.path.isfile(absolute_file_path):
        return f'Error: File "{file_path}" not found.'
    
    if not absolute_file_path.endswith('.py'):
        return f'Error: "{file_path}" is not a Python file.'
    # print(f"Working directory: {os.path.abspath(working_directory)}")
    # print(f"File path: {file_path}")
    # print(f"Absolute file path: {absolute_file_path}")
    # print(f"Starts with working dir? {absolute_file_path.startswith(os.path.abspath(working_directory))}")

    try:
        result = subprocess.run(['python3', absolute_file_path], text=True, cwd = working_directory, timeout=30, stderr=subprocess.PIPE, stdout=subprocess.PIPE)
        if result.returncode != 0:
            return_string = f'STDOUT: {result.stdout.strip()}\nSTDERR: {result.stderr.strip()}\nProcess exited with code {result.returncode}'
            
        elif result.stdout.strip() == '' and result.stderr.strip() == '':
            return_string = f'No output produced'

        else:
            return_string = f'STDOUT: {result.stdout.strip()}\nSTDERR: {result.stderr.strip()}'

        return return_string
        
    except Exception as e:
        return f"Error: executing Python file: {e}"