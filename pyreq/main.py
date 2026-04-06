import re
import ast
import sys
import argparse
import subprocess
from pathlib import Path
from pyreq.utils import *
from typing import Optional


# Return top-level module names imported in a single .py file
def collect_imports_from_file(filepath: Path) -> set[str]:
    
    imports: set[str] = set()
    try:
        source = filepath.read_text(encoding="utf-8", errors="ignore")
        tree = ast.parse(source, filename=str(filepath))
    except SyntaxError:
        # Fall back to regex for files that can't be parsed (like Python 2)
        return collect_imports_regex(filepath)

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module and node.level == 0:          # absolute imports only
                imports.add(node.module.split(".")[0])

    return imports


# Regex fallback for non-parseable files
def collect_imports_regex(filepath: Path) -> set[str]:
    
    imports: set[str] = set()
    pattern = re.compile(
        r"^\s*(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_]*)", re.MULTILINE
    )
    text = filepath.read_text(encoding="utf-8", errors="ignore")
    for match in pattern.finditer(text):
        imports.add(match.group(1))
    return imports


# search all files in the project folder and fetch imports, local modules
def collect_all_imports(project_root: Path) -> tuple[set[str], set[str]]:
    
    all_imports: set[str] = set()
    local_names: set[str] = set()

    # discover all local module names in the project tree
    for py_file in project_root.rglob("*.py"):
        if any(p in py_file.parts for p in SKIP_DIRS):
            continue
        # Every .py file is a potential module
        if py_file.stem != "__init__":
            local_names.add(py_file.stem)
        # Every directory containing __init__.py is a package
        if py_file.name == "__init__.py":
            local_names.add(py_file.parent.name)

    # collect imports
    for py_file in project_root.rglob("*.py"):
        if any(p in py_file.parts for p in SKIP_DIRS):
            continue
        all_imports |= collect_imports_from_file(py_file)

    return all_imports, local_names


# search pip freeze file pakage name and its version {package_name_lower: 'Package==version'}
def parse_pip_freeze(source: Optional[str]) -> dict[str, str]:
    
    if source is None:
        raw = subprocess.check_output([sys.executable, "-m", "pip", "freeze"], text=True)
    else:
        raw = Path(source).read_text(encoding="utf-8")

    packages: dict[str, str] = {}
    for line in raw.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        # Handle editable installs: -e git+...#egg=pkgname
        if line.startswith("-e"):
            m = re.search(r"#egg=([A-Za-z0-9_\-]+)", line)
            if m:
                name = m.group(1)
                packages[name.lower().replace("-", "_")] = line
            continue
        # Normal: Package==1.2.3  or  Package @ file://...
        m = re.match(r"^([A-Za-z0-9_\-\.]+)", line)
        if m:
            name = m.group(1)
            packages[name.lower().replace("-", "_")] = line
    return packages


# filter stdlib and alias map and normalize hyphens
def resolve_import_to_package(import_name: str, pip_packages: dict[str, str]) -> Optional[str]:

    if import_name in STDLIB_MODULES:
        return None

    # check explicit alias map
    alias = KNOWN_ALIASES.get(import_name)
    if alias:
        key = alias.lower().replace("-", "_")
        if key in pip_packages:
            return pip_packages[key]

    # direct name match (case-insensitive, normalise hyphens)
    key = import_name.lower().replace("-", "_")
    if key in pip_packages:
        return pip_packages[key]

    matches = [v for k, v in pip_packages.items() if k.startswith(key + "_") or k == key]
    if len(matches) == 1:
        return matches[0]

    return None


# check env and saves requirements.txt file in root project folder
def generate_requirements(project_root: str, pip_freeze_source: Optional[str], output_file: Optional[str], verbose: bool = True) -> list[str]:
    
    root = Path(project_root).resolve()
    if not root.exists():
        raise FileNotFoundError(f"Project root not found: {root}")

    print(f"\n📁  Scanning project : {root}")

    # collect imports + discover local module names
    all_imports, local_names = collect_all_imports(root)
    
    print(f"🔍  Unique top-level imports found : {len(all_imports)}")
    print(f"🏠  Local modules discovered       : {len(local_names)}")

    # parse pip freeze
    pip_packages = parse_pip_freeze(pip_freeze_source)
    
    print(f"📦  Packages in environment        : {len(pip_packages)}")

    resolved:      dict[str, str] = {}   # pkg_key -> freeze line
    stdlib_hits:   list[str] = []
    local_skipped: list[str] = []
    truly_missing: list[str] = []

    for imp in sorted(all_imports):
        # stdlib first
        if imp in STDLIB_MODULES:
            stdlib_hits.append(imp)
            continue

        # try to resolve against installed packages
        line = resolve_import_to_package(imp, pip_packages)
        if line:
            pkg_key = re.split(r"[=@\s]", line)[0].lower().replace("-", "_")
            resolved[pkg_key] = line
            continue

        # not in env is it a local module/package
        if imp in local_names:
            local_skipped.append(imp)
        else:
            truly_missing.append(imp)

    requirement_lines = sorted(resolved.values(), key=str.lower)

    # write requirements.txt
    output_path = Path(output_file) if output_file else root / "requirements.txt"
    output_path.write_text("\n".join(requirement_lines) + "\n", encoding="utf-8")

    print(f"\n✅  requirements.txt written to    : {output_path}")
    print(f"    • Matched packages  : {len(requirement_lines)}")
    print(f"    • Stdlib (skipped)  : {len(stdlib_hits)}")
    print(f"    • Local (skipped)   : {len(local_skipped)}")
    print(f"    • Not installed     : {len(truly_missing)}")

    if verbose and local_skipped:
        print("\n🏠  Local modules skipped (found as files/packages in project):")
        for name in sorted(local_skipped):
            print(f"    - {name}")

    if truly_missing:
        print("\n❌  The following imports are NOT installed in your environment:")
        print("    Install them with:\n")
        print(f"    pip install {' '.join(sorted(truly_missing))}\n")
        print("    Or one by one:")
        for name in sorted(truly_missing):
            print(f"      pip install {name}")

    return requirement_lines


# command line args parsing
def main():
    parser = argparse.ArgumentParser(
        description="Generate minimal requirements.txt from project imports.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "--project", "-p",
        required=True,
        help="Root directory of your project",
    )
    parser.add_argument(
        "--pip-freeze", "-f",
        default=None,
        dest="pip_freeze",
        metavar="FILE",
        help=(
            "Path to a file containing `pip freeze` output, "
            "or omit to run `pip freeze` live in the current environment."
        ),
    )
    parser.add_argument(
        "--output", "-o",
        default=None,
        help="Output file path (default: <project>/requirements.txt)",
    )
    parser.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Suppress unresolved-imports list",
    )

    args = parser.parse_args()
    generate_requirements(
        project_root=args.project,
        pip_freeze_source=args.pip_freeze,
        output_file=args.output,
        verbose=not args.quiet,
    )


# magic starts here
if __name__ == "__main__":
    main()
