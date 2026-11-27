import json
import sys
import io
import tokenize

MAX_TOTAL_WORDS = 5000
MAX_CELL_WORDS = 100
MAX_CODE_LINES = 30
MAX_FIGURES = 15
FIGURE_TYPES = ("image/png", "image/jpeg", "image/svg+xml")


def cell_text(cell):
    source = cell.get("source", "")
    return "".join(source) if isinstance(source, list) else source


def has_comment(code):
    try:
        tokens = tokenize.generate_tokens(io.StringIO(code).readline)
        return any(tok.type == tokenize.COMMENT for tok in tokens)
    except (tokenize.TokenError, IndentationError, SyntaxError):
        return any(line.strip().startswith("#") for line in code.splitlines())


def count_figures(cell):
    total = 0
    for output in cell.get("outputs", []):
        data = output.get("data", {})
        if any(kind in data for kind in FIGURE_TYPES):
            total += 1
    return total


def check(path):
    with open(path, encoding="utf-8") as f:
        notebook = json.load(f)

    problems = []
    total_words = 0
    total_figures = 0

    for number, cell in enumerate(notebook.get("cells", []), start=1):
        text = cell_text(cell)
        kind = cell.get("cell_type")

        if kind == "markdown":
            words = len(text.split())
            total_words += words
            if words > MAX_CELL_WORDS:
                problems.append(f"Cell {number}: Markdown has {words} words (max {MAX_CELL_WORDS})")

        elif kind == "code":
            lines = [line for line in text.splitlines() if line.strip()]
            if len(lines) > MAX_CODE_LINES:
                problems.append(f"Cell {number}: code has {len(lines)} lines (max {MAX_CODE_LINES})")
            if has_comment(text):
                problems.append(f"Cell {number}: code contains a comment")
            total_figures += count_figures(cell)

    if total_words > MAX_TOTAL_WORDS:
        problems.append(f"Notebook: {total_words} Markdown words in total (max {MAX_TOTAL_WORDS})")
    if total_figures > MAX_FIGURES:
        problems.append(f"Notebook: {total_figures} figures (max {MAX_FIGURES})")

    print(f"Markdown words: {total_words}/{MAX_TOTAL_WORDS}")
    print(f"Figures: {total_figures}/{MAX_FIGURES}")
    if problems:
        print(f"\n{len(problems)} problem(s) found:")
        for problem in problems:
            print(" - " + problem)
    else:
        print("\nNo problems found.")
    return not problems


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python check_notebook.py <notebook.ipynb>")
        sys.exit(2)
    sys.exit(0 if check(sys.argv[1]) else 1)
