import os

def _choose_file_if_present(f1: str, f2: str, f3: str|None) -> str | None:
    if f1 is not None and os.path.exists(f1):
        return os.path.abspath(f1).strip()
    if f2 is not None and os.path.exists(f2):
        return os.path.abspath(f2).strip()
    if f3 is not None and os.path.exists(f3):
        return os.path.abspath(f3).strip()
    return None