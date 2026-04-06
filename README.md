## 🧠 pyreq

> Generate a minimal, accurate `requirements.txt` for any Python project even when you share one giant environment across all your projects.

No more need copy pasting `pip freeze` output and manually removing hundreds of packages that have nothing to do with your project. `pyreq` scans your actual source files, figures out what you really import, and produces a clean `requirements.txt` with only what's needed.

---

### The Problem

If you work on multiple Python projects but use a single shared virtual environment (or your system Python), running `pip freeze > requirements.txt` dumps **every** package ever installed — including transitive dependencies and packages from completely unrelated projects.

This tool solves that by:
1. Scanning all `.py` files in your project for `import` statements
2. Cross-referencing them against your environment's installed packages
3. Writing only the packages your project **actually uses**

---

### Features

- 🔇 **stdlib filtering** — skips `os`, `sys`, `json`, `re`, etc. automatically
- 🏠 **Local module detection** — skips your own `config.py`, `utils/`, `models/` etc. and tells you which ones were skipped
- 📦 **40+ known import aliases** mapped correctly (`PIL` → `Pillow`, `cv2` → `opencv-python`, `sklearn` → `scikit-learn`, `yaml` → `PyYAML`, and more)
- ❌ **Missing package detection** — if an import isn't installed, it tells you exactly what to `pip install`
- 🔌 **Flexible pip freeze input** — use your live environment, a saved file, or pipe from stdin
- 🚫 **Zero dependencies** — runs on Python 3.9+ stdlib only
- - ✅ **AST-based import parsing** — accurate, not just regex guessing
- ✅ **Regex fallback** for files that can't be parsed (e.g. legacy Python 2 syntax)

---

### Requirements

- Python **3.9+**
- No third-party packages needed

---

### Installation

Just download the single script — no install step required:

```bash
# Clone the repo
git clone https://github.com/meharehsaan/pyreq.git
cd pyreq

---

## Usage

### Option 1 — Use your currently active environment (simplest)

```bash
python main.py --project /path/to/your/project
```

This runs `pip freeze` live against whatever Python environment you're currently in.

---

### Option 2 — Provide a saved `pip freeze` file

Useful when your project environment is different from where you run the script:

```bash
# Save your environment first
pip freeze > my_env.txt

# Then generate requirements
python main.py --project /path/to/project --pip-freeze my_env.txt
```

---

### Option 3 — Custom output path

By default, `requirements.txt` is written into the project root. Override with `--output`:

```bash
python main.py --project ./myapp --output ./myapp/requirements.txt
```

---

### All CLI flags

| Flag | Short | Description |
|---|---|---|
| `--project PATH` | `-p` | **(Required)** Root directory of your project |
| `--pip-freeze FILE` | `-f` | Path to pip freeze file, `-` for stdin, or omit to run live |
| `--output FILE` | `-o` | Output path (default: `<project>/requirements.txt`) |
| `--quiet` | `-q` | Suppress the local-modules and unresolved-imports lists |

---

## Example Output

```bash

📁  Scanning project : /home/user/myproject
🔍  Unique top-level imports found : 24
🏠  Local modules discovered       : 5
📦  Packages in environment        : 187

✅  requirements.txt written to    : /home/user/myproject/requirements.txt
    • Matched packages  : 11
    • Stdlib (skipped)  : 8
    • Local (skipped)   : 5
    • Not installed     : 0

🏠  Local modules skipped (found as files/packages in project):
    - config
    - logger
    - models
    - utils
    - schemas
```

```

### Output

The generated `requirements.txt` might look like:


anthropic == 0.25.0
fastapi == 0.110.0
httpx == 0.27.0
pydantic == 2.6.4
python-dotenv == 1.0.1
redis == 5.0.3
sqlalchemy == 2.0.29
uvicorn == 0.29.0

---

### Adding Custom Aliases

If you use a package with an unusual import name, add it to `KNOWN_ALIASES` in utils at the top of the script:

```python
KNOWN_ALIASES: dict[str, str] = {
    # existing entries ...
    "my_import_name": "pypi-package-name",
}
```

---

### Limitations

- **Dynamic imports** like `importlib.import_module("something")` or `__import__("pkg")` are not detected — only static `import` and `from ... import` statements are scanned.
- **Relative imports** (e.g. `from . import utils`) are intentionally ignored — they are always local.
- If two installed packages share the same import name, the tool may pick the wrong one. Add an explicit alias to resolve it.

---

### Contributing

Pull requests are welcome! Some ideas for contributions:

- Support for `pyproject.toml` or `setup.cfg` output formats
- A `--dry-run` flag that prints without writing
- Support for scanning Jupyter notebooks (`.ipynb`)
- Auto-detection of commonly confused package name pairs


---

Best Regards - [Mehar Ehsaan](https://github.com/meharehsaan)
