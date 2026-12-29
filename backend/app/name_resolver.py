"""Offline chemical-name conversion through the OPSIN command-line tool."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

NAME_ALIASES = {"aspirin": "acetylsalicylic acid"}


class NameResolverUnavailable(RuntimeError):
    pass


class NameResolutionError(ValueError):
    pass


def resolve_name(name: str, jar_path: Path) -> tuple[str, str | None]:
    chemical_name = name.strip()
    if not chemical_name or any(char in chemical_name for char in "\r\n\t\x00"):
        raise NameResolutionError("Enter one chemical name without tabs or line breaks.")
    opsin_name = NAME_ALIASES.get(chemical_name.casefold(), chemical_name)

    java = shutil.which("java")
    if not java or not jar_path.is_file():
        raise NameResolverUnavailable(
            "Offline name conversion is not installed. Run scripts/install_opsin.sh and ensure Java is available."
        )

    try:
        result = subprocess.run(
            [java, "-jar", str(jar_path), "-o", "smi", "-n"],
            input=opsin_name + "\n",
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise NameResolutionError("Chemical-name conversion timed out; try a shorter systematic name.") from exc
    except OSError as exc:
        raise NameResolverUnavailable(f"Could not start the local Java name converter: {exc}") from exc

    if result.returncode != 0:
        detail = result.stderr.strip() or "OPSIN returned an error."
        raise NameResolutionError(f"Chemical-name conversion failed: {detail[:500]}")

    warning = result.stderr.strip()
    if warning == "Run the jar using the -h flag for help. Enter a chemical name to begin:":
        warning = ""
    for line in reversed(result.stdout.splitlines()):
        if "\t" not in line:
            continue
        smiles, returned_name = line.rsplit("\t", 1)
        if returned_name == opsin_name:
            if not smiles.strip():
                break
            return smiles.strip(), warning or None

    raise NameResolutionError(
        "OPSIN could not interpret that name. Try a supported systematic/IUPAC chemical name or enter SMILES."
    )
