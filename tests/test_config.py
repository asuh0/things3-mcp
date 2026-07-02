import pytest

from things3_mcp import config


@pytest.fixture(autouse=True)
def reset_env_loader(monkeypatch):
    config._ENV_LOADED = False
    monkeypatch.delenv("THINGS_AUTH_TOKEN", raising=False)


def test_get_auth_token_from_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("THINGS_AUTH_TOKEN=token-from-dotenv\n")
    monkeypatch.chdir(tmp_path)
    assert config.get_auth_token() == "token-from-dotenv"


def test_get_auth_token_from_env_var(monkeypatch):
    monkeypatch.setenv("THINGS_AUTH_TOKEN", "token-from-env")
    assert config.get_auth_token() == "token-from-env"


def test_require_auth_token_raises_when_missing(monkeypatch):
    monkeypatch.setattr(config, "get_auth_token", lambda: None)
    with pytest.raises(ValueError, match="THINGS_AUTH_TOKEN is required"):
        config.require_auth_token()


def test_env_var_overrides_dotenv(tmp_path, monkeypatch):
    env_file = tmp_path / ".env"
    env_file.write_text("THINGS_AUTH_TOKEN=from-file\n")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("THINGS_AUTH_TOKEN", "from-env")
    assert config.get_auth_token() == "from-env"
