import os


def get_files_info(working_directory, directory=None):
    if directory is None:
        directory = ""
    
    """
    Get information about files in the specified directory.

    Args:
        working_directory (str): The base directory to search for files.
        directory (str, optional): The specific subdirectory to search within. Defaults to None.

    Returns:
        list: A list of dictionaries containing file information.
    """
    

    if not os.path.abspath(os.path.join(working_directory, directory)).startswith(os.path.abspath(working_directory)): 
        return f'Error: Cannot list "{directory}" as it is outside the permitted working directory'
   
    
    if not os.path.isdir(os.path.join(os.path.abspath(working_directory), directory)):
        return f'Error: "{directory}" is not a directory'
    try:
        files_info = []
        target_directory = os.path.join(working_directory, directory)
        list_of_item_names = os.listdir(target_directory)
        for item_name in list_of_item_names:
                file_path = os.path.join(target_directory, item_name)
                if os.path.isdir(file_path):
                     size = "128"  # Directories do not have a size in the same way files do
                else:
                     size = os.path.getsize(file_path)
                file_info = {
                    "name": item_name,
                    # "path": file_path,
                   
                    "file_size": size,
                    "is_directory": os.path.isdir(file_path),
                        
                }
                files_info.append(file_info)
                # for file in files_info:
     
    except Exception as e:
        return f"Error: oopsy daisy, something went wrong while trying to list files in {directory} - {str(e)}"
    final_string_list =[]            #     print(f"{file}: , file_size={file_info['size']} bytes, is_dir={file_info['is_directory']}")final_string =[]
    for item in files_info:
        final_string_list.append(f"- {item['name']}: file_size={item['file_size']} bytes, is_dir={item['is_directory']}")
    return "\n".join(final_string_list)

# x = get_files_info("/Volumes/HOMEX/brianx/Developing_Boomer/Training_n_Studies/Boot.dev/AI_Agent_Course", "calculator" )

