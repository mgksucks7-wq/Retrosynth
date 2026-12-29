from types import SimpleNamespace

import pytest

from backend.app import name_resolver


def test_resolve_name_runs_opsin_locally_and_returns_named_smiles(tmp_path, monkeypatch):
    jar = tmp_path / "opsin.jar"
    jar.touch()
    calls = {}

    def fake_run(command, **kwargs):
        calls.update(command=command, kwargs=kwargs)
        return SimpleNamespace(
            returncode=0,
            stdout="Run the jar using -h for help.\nC(C)O\tethanol\n",
            stderr="Run the jar using the -h flag for help. Enter a chemical name to begin:",
        )

    monkeypatch.setattr(name_resolver.shutil, "which", lambda _: "/usr/bin/java")
    monkeypatch.setattr(name_resolver.subprocess, "run", fake_run)

    assert name_resolver.resolve_name(" ethanol ", jar) == ("C(C)O", None)
    assert calls["command"] == ["/usr/bin/java", "-jar", str(jar), "-o", "smi", "-n"]
    assert calls["kwargs"]["input"] == "ethanol\n"
    assert calls["kwargs"]["timeout"] == 10
    assert "shell" not in calls["kwargs"]


def test_resolve_name_rejects_names_opsin_cannot_parse(tmp_path, monkeypatch):
    jar = tmp_path / "opsin.jar"
    jar.touch()
    monkeypatch.setattr(name_resolver.shutil, "which", lambda _: "/usr/bin/java")
    monkeypatch.setattr(
        name_resolver.subprocess,
        "run",
        lambda *args, **kwargs: SimpleNamespace(
            returncode=0, stdout="unobtainium is unparsable\n\tunobtainium\n", stderr=""
        ),
    )

    with pytest.raises(name_resolver.NameResolutionError, match="could not interpret"):
        name_resolver.resolve_name("unobtainium", jar)


def test_resolve_name_supports_local_aspirin_alias(tmp_path, monkeypatch):
    jar = tmp_path / "opsin.jar"
    jar.touch()
    calls = {}

    def fake_run(command, **kwargs):
        calls["input"] = kwargs["input"]
        return SimpleNamespace(
            returncode=0,
            stdout="CC(=O)OC1=CC=CC=C1C(=O)O\tacetylsalicylic acid\n",
            stderr="",
        )

    monkeypatch.setattr(name_resolver.shutil, "which", lambda _: "/usr/bin/java")
    monkeypatch.setattr(name_resolver.subprocess, "run", fake_run)

    smiles, _ = name_resolver.resolve_name("Aspirin", jar)
    assert calls["input"] == "acetylsalicylic acid\n"
    assert smiles == "CC(=O)OC1=CC=CC=C1C(=O)O"


def test_resolve_name_requires_java_and_opsin_jar(tmp_path, monkeypatch):
    jar = tmp_path / "missing.jar"
    monkeypatch.setattr(name_resolver.shutil, "which", lambda _: None)

    with pytest.raises(name_resolver.NameResolverUnavailable, match="not installed"):
        name_resolver.resolve_name("ethanol", jar)


def test_resolve_name_rejects_line_breaks_and_timeout(tmp_path, monkeypatch):
    jar = tmp_path / "opsin.jar"
    jar.touch()
    monkeypatch.setattr(name_resolver.shutil, "which", lambda _: "/usr/bin/java")

    with pytest.raises(name_resolver.NameResolutionError, match="without tabs or line breaks"):
        name_resolver.resolve_name("ethanol\nacetone", jar)

    def timeout(*args, **kwargs):
        raise name_resolver.subprocess.TimeoutExpired(args[0], kwargs["timeout"])

    monkeypatch.setattr(name_resolver.subprocess, "run", timeout)
    with pytest.raises(name_resolver.NameResolutionError, match="timed out"):
        name_resolver.resolve_name("ethanol", jar)
