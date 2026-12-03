"""Gera index.html autocontido com os módulos Python embutidos."""
from pathlib import Path
import json
root=Path(__file__).resolve().parent
sources={n:(root/n).read_text(encoding='utf-8') for n in ['etapa1.py','etapa2.py','etapa3.py','etapa4.py','etapa5.py','main.py','web_bridge.py']}
html=(root/'web_template.html').read_text(encoding='utf-8')
(root/'index.html').write_text(html.replace('__PYTHON_SOURCES__',json.dumps(sources,ensure_ascii=False).replace('<','\\u003c')),encoding='utf-8')
