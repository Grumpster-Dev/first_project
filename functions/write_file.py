import os

def write_file(working_directory, file_path, content):
    """
    Write content to a file in the specified directory.

    Args:
        working_directory (str): The base directory to write files.
        file_path (str): The path to the file relative to the working directory.
        content (str): The content to write to the file.

    Returns:
        str: A success message or an error message if the operation fails.
    """
    # full_path = os.path.join(working_directory, file_path)  
    

        
    absolute_file_path = os.path.join(os.path.abspath(working_directory), file_path)
    
    if not absolute_file_path.startswith(os.path.abspath(working_directory)):
        return f'Error: Cannot write to "{file_path}" as it is outside the permitted working directory'
    
    try:
        if not os.path.exists(absolute_file_path):
            # Create the directory if it does not exist
            os.makedirs(os.path.dirname(absolute_file_path), exist_ok=True)
        with open(absolute_file_path, 'w') as file:
            file.write(content)
        return f'Successfully wrote to "{file_path}" ({len(content)} characters written)'
    except Exception as e:
        return f"Error: {str(e)}"