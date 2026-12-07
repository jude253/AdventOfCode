def get_file_contents(input_file_path: str) -> str:
    file_contents = ""
    with open(input_file_path) as f:
        file_contents = f.read()
    return file_contents
