"""Package the source, documentation and evaluation assets without model weights."""
from io import BytesIO
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
TOP_LEVEL = (
    "app.py", "models.py", "details.py", "evaluate.py", "bundle.py", "requirements.txt",
    "README.md", "PROJECT_REPORT.md", "results.json", ".gitignore",
)


def build_archive():
    file = BytesIO()
    with ZipFile(file, mode="w", compression=ZIP_DEFLATED) as archive:
        paths = [ROOT / name for name in TOP_LEVEL]
        for directory in ("data", "tests", "web"):
            paths.extend(
                path for path in (ROOT / directory).rglob("*")
                if path.is_file() and "__pycache__" not in path.parts
            )
        for path in sorted(paths):
            if path.is_file():
                archive.write(path, Path("BolTranslate") / path.relative_to(ROOT))
    return file.getvalue()


if __name__ == "__main__":
    import sys

    Path(sys.argv[1]).write_bytes(build_archive())
