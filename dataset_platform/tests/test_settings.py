import importlib


def test_settings_coerce_release_debug_value(monkeypatch) -> None:
    monkeypatch.setenv("DEBUG", "release")
    import dataset_platform.configs.settings as settings_module

    reloaded = importlib.reload(settings_module)

    assert reloaded.Settings().debug is False
