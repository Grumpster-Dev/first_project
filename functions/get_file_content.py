import os


def get_file_content(working_directory, file_path):
    """
    Get the content of a file in the specified directory.

    Args:
        working_directory (str): The base directory to search for files.
        file_path (str): The path to the file relative to the working directory.

    Returns:
        str: The content of the file or an error message if the file does not exist.
    """
    
    absolute_file_path = os.path.join(os.path.abspath(working_directory), file_path)
    
    if not absolute_file_path.startswith(os.path.abspath(working_directory)):
        return f'Error: Cannot read "{file_path}" as it is outside the permitted working directory'
    
    if not os.path.isfile(absolute_file_path):
        return f'Error: File not found or is not a regular file: "{file_path}" '
    
    try:
        MAX_CHARS = 10000
        with open(absolute_file_path, 'r') as file:
            content = file.read(MAX_CHARS)
        if len(content) >= MAX_CHARS:   
            content += "\n\n[File '{file_path}' truncated at 10,000 characters]"

        return content
    except Exception as e:
        return f"Error: oopsy daisy, something went wrong while trying to read {file_path} - {str(e)}"