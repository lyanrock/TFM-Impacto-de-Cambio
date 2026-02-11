def find_function_in_file(filepath: str, line_number: int):
    with open(filepath, "r", encoding="latin-1", errors="ignore") as f:
        lines = f.readlines()

    func_name = None
    for i, line in enumerate(lines):
        if "function " in line.lower():
            name = line.lower().replace("function", "").strip()
            name = name.split("(")[0].strip()
            func_name = name
        if i + 1 == line_number:
            return func_name

    return func_name
