import pytest

from src.llm.client import ApertusConfigError, load_apertus_config

_VARIABLES = ("LLM_NAME", "LLM_BASE_URL", "LLM_API_KEY")


@pytest.fixture(autouse=True)
def _clear_apertus_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in _VARIABLES:
        monkeypatch.delenv(variable, raising=False)
    monkeypatch.setattr("src.llm.client.load_dotenv", lambda: None)


@pytest.mark.parametrize("missing_variable", _VARIABLES)
def test_raises_when_one_variable_is_missing(
    missing_variable: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    for variable in _VARIABLES:
        if variable != missing_variable:
            monkeypatch.setenv(variable, "set")

    with pytest.raises(ApertusConfigError, match=missing_variable):
        load_apertus_config()


def test_raises_when_every_variable_is_missing() -> None:
    with pytest.raises(ApertusConfigError):
        load_apertus_config()


def test_succeeds_when_every_variable_is_set(monkeypatch: pytest.MonkeyPatch) -> None:
    for variable in _VARIABLES:
        monkeypatch.setenv(variable, f"{variable}-value")

    config = load_apertus_config()

    assert config.name == "LLM_NAME-value"
    assert config.base_url == "LLM_BASE_URL-value"
    assert config.api_key == "LLM_API_KEY-value"
