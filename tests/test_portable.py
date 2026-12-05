from pathlib import Path

from printtool.core import settings


def test_settings_beside_the_exe_when_a_portable_file_is_there(tmp_path, monkeypatch):
    exe_dir = tmp_path / "app"
    exe_dir.mkdir()
    (exe_dir / "portable").write_text("")
    monkeypatch.setattr(settings, "app_dir", lambda: exe_dir)
    assert settings.is_portable()
    assert settings.settings_path() == exe_dir / "settings.yaml"


def test_settings_in_the_users_folder_without_it(tmp_path, monkeypatch):
    exe_dir = tmp_path / "app"
    exe_dir.mkdir()
    monkeypatch.setattr(settings, "app_dir", lambda: exe_dir)
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    assert not settings.is_portable()
    assert settings.settings_path() == tmp_path / "local" / "printtool" / "settings.yaml"


def test_run_from_python_is_never_portable(monkeypatch):
    monkeypatch.setattr(settings, "app_dir", lambda: None)
    assert not settings.is_portable()


def test_language_is_a_setting(tmp_path):
    path = tmp_path / "settings.yaml"
    assert settings.load_defaults(path)["language"] == "en-US"
    settings.save_defaults({"language": "bn"}, path)
    assert settings.load_defaults(path)["language"] == "bn"
