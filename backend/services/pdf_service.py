from pathlib import Path
from typing import Dict
import os
import sys

from jinja2 import Template


def render_resume_html(template_path: str, context: Dict) -> str:
    raw = Path(template_path).read_text(encoding="utf-8")
    return Template(raw).render(**context)


def generate_resume_pdf(template_path: str, context: Dict, output_path: str) -> str:
    try:
        if sys.platform.startswith("win"):
            gtk_bin = r"C:\msys64\ucrt64\bin"
            if os.path.isdir(gtk_bin):
                os.environ["PATH"] = f"{gtk_bin};{os.environ.get('PATH', '')}"
                if hasattr(os, "add_dll_directory"):
                    os.add_dll_directory(gtk_bin)
        from weasyprint import HTML
    except Exception as exc:
        raise RuntimeError(
            "WeasyPrint runtime dependencies are missing on this system. "
            "Install GTK/Pango prerequisites to enable PDF generation."
        ) from exc
    html = render_resume_html(template_path, context)
    HTML(string=html).write_pdf(output_path)
    return output_path
