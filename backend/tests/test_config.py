"""Settings load in layers: base.yaml < <APP_ENV>.yaml < environment variables."""

from pathlib import Path

import pytest

from app.core.config import Settings


@pytest.fixture
def config_dir(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "base.yaml").write_text("app_name: FromBase\nlog_level: INFO\nlog_json: true\n")
    (tmp_path / "staging.yaml").write_text("log_level: WARNING\n")
    monkeypatch.setenv("CONFIG_DIR", str(tmp_path))
    monkeypatch.setenv("APP_ENV", "staging")
    # Make sure the developer's own environment can't leak into these tests.
    for name in ("LOG_LEVEL", "LOG_JSON", "APP_NAME", "GIT_SHA"):
        monkeypatch.delenv(name, raising=False)
    return tmp_path


@pytest.mark.usefixtures("config_dir")
def test_base_yaml_provides_defaults() -> None:
    settings = Settings()

    assert settings.app_name == "FromBase"
    assert settings.log_json is True


@pytest.mark.usefixtures("config_dir")
def test_environment_yaml_overrides_base() -> None:
    assert Settings().log_level == "WARNING"


@pytest.mark.usefixtures("config_dir")
def test_environment_variables_override_yaml(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LOG_LEVEL", "ERROR")
    monkeypatch.setenv("GIT_SHA", "abc1234")

    settings = Settings()

    assert settings.log_level == "ERROR"
    assert settings.git_sha == "abc1234"


def test_missing_environment_yaml_is_allowed(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("APP_ENV", "production")  # no production.yaml in config_dir

    settings = Settings()

    assert settings.app_env == "production"
    assert settings.log_level == "INFO"  # from base.yaml


@pytest.mark.usefixtures("config_dir")
def test_invalid_value_is_rejected_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    # Bad configuration should stop the app immediately, not fail later.
    monkeypatch.setenv("LOG_LEVEL", "LOUD")

    with pytest.raises(ValueError, match="log_level"):
        Settings()


def test_get_settings_reads_once_and_reuses_the_result(
    config_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.core.config import get_settings

    get_settings.cache_clear()
    first = get_settings()
    monkeypatch.setenv("LOG_LEVEL", "ERROR")  # a later change is not picked up…

    assert get_settings() is first  # …because settings are read once per process
    assert first.app_name == "FromBase"
    get_settings.cache_clear()  # don't leak this instance into other tests
