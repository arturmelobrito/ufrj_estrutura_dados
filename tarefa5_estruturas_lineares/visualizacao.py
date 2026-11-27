"""Abre o SVG com o visualizador disponível no sistema."""

from base64 import b64encode
import os
from pathlib import Path
from platform import release
import subprocess
import sys
import webbrowser


def abrir_svg(caminho: Path) -> bool:
    if caminho.suffix.lower() != ".svg":
        return False
    try:
        if sys.platform == "win32":
            os.startfile(caminho)
            return True
        if sys.platform == "linux" and (
            "WSL_DISTRO_NAME" in os.environ or "microsoft" in release().lower()
        ):
            return _abrir_no_windows_pelo_wsl(caminho)
        return webbrowser.open(caminho.as_uri())
    except (OSError, subprocess.SubprocessError):
        return False


def _abrir_no_windows_pelo_wsl(caminho: Path) -> bool:
    convertido = subprocess.run(
        ["wslpath", "-w", str(caminho)],
        check=True,
        capture_output=True,
        encoding="utf-8",
        timeout=10,
    ).stdout.rstrip("\r\n")
    # O literal preserva apóstrofos e o comando codificado preserva Unicode e espaços.
    literal = convertido.replace("'", "''")
    comando = f"Start-Process -FilePath '{literal}' -ErrorAction Stop"
    codificado = b64encode(comando.encode("utf-16-le")).decode("ascii")
    processo = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", codificado],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=10,
    )
    return processo.returncode == 0
