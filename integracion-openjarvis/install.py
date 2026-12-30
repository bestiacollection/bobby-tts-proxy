"""Instala el backend "bobby" en OpenJarvis.

Ejecutar con el mismo Python que usa OpenJarvis, y repetir tras actualizarlo:
    python integracion-openjarvis/install.py
"""

import importlib.util
import shutil
import sys
from pathlib import Path

ANCHOR = '"openai_tts")'


def main() -> None:
    spec = importlib.util.find_spec("openjarvis")
    if spec is None or not spec.submodule_search_locations:
        sys.exit("OpenJarvis no está instalado en este Python.")
    speech = Path(list(spec.submodule_search_locations)[0]) / "speech"
    init = speech / "__init__.py"
    source = init.read_text(encoding="utf-8")

    if '"bobby_tts"' not in source:
        if source.count(ANCHOR) != 1:
            sys.exit(f"Versión de OpenJarvis no compatible: revisa {init}")
        source = source.replace(ANCHOR, '"openai_tts", "bobby_tts")')
    shutil.copyfile(Path(__file__).with_name("bobby_tts.py"), speech / "bobby_tts.py")
    init.write_text(source, encoding="utf-8")
    print(f"Backend 'bobby' instalado en {speech}")


if __name__ == "__main__":
    main()
