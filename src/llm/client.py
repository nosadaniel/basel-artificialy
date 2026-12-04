import os

from dotenv import load_dotenv
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, SecretStr

_REQUIRED_VARIABLES = ("LLM_NAME", "LLM_BASE_URL", "LLM_API_KEY")


class ApertusConfigError(Exception):
    """Raised when `LLM_NAME`, `LLM_BASE_URL` or `LLM_API_KEY` is not set."""


class ApertusConfig(BaseModel, frozen=True):
    """The configuration needed to reach the Apertus endpoint."""

    name: str
    base_url: str
    api_key: str


def load_apertus_config() -> ApertusConfig:
    """Read `LLM_NAME`, `LLM_BASE_URL` and `LLM_API_KEY` from the environment.

    Loads a local `.env` first, if present, without overriding variables already set.

    Raises:
        ApertusConfigError: If one of the three variables is not set.
    """
    load_dotenv()

    missing = [variable for variable in _REQUIRED_VARIABLES if not os.environ.get(variable)]
    if missing:
        raise ApertusConfigError(
            f"Missing environment variable(s): {', '.join(missing)}. Set them (e.g. in a "
            "local .env, see .env.example) before reaching Apertus."
        )

    return ApertusConfig(
        name=os.environ["LLM_NAME"],
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )


def get_apertus_client(config: ApertusConfig | None = None) -> ChatOpenAI:
    """Build the Apertus chat client, used for both text-only and multimodal calls.

    Args:
        config: The endpoint configuration; read from the environment if not given.
    """
    config = config or load_apertus_config()

    return ChatOpenAI(
        base_url=config.base_url, api_key=SecretStr(config.api_key), model=config.name
    )
