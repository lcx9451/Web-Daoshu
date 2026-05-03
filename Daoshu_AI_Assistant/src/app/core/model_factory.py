from langchain.chat_models import init_chat_model
from langchain_community.chat_models import ChatTongyi
from langchain_community.embeddings import DashScopeEmbeddings, OpenAIEmbeddings
from langchain_core.embeddings import Embeddings
from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from app.utils import get_logger
logger = get_logger(__name__)


def create_model_instance(**kwargs):
    try:
        provider = kwargs.get("provider")
        kwargs.pop("provider", None)

        if provider == "local":
            return ChatOllama(**kwargs)

        elif provider == "tongyi":
            return ChatTongyi(**kwargs)

        elif provider == "openai":
            return ChatOpenAI(**kwargs)

        return init_chat_model(**kwargs)

    except Exception as e:
        logger.error(f"模型初始化失败：{str(e)}", exc_info=True)
        raise ValueError(f"模型初始化失败：{str(e)}") from e


def create_embedding_instance(**kwargs) -> Embeddings:
    try:
        provider = kwargs.pop("provider", None)

        if provider == "dashscope":
            return DashScopeEmbeddings(**kwargs)
        elif provider == "openai":
            return OpenAIEmbeddings(**kwargs)
        raise ValueError(f"不支持的向量提供商：{provider}")
    except Exception as e:
        logger.error(f"向量模型初始化失败：{str(e)}", exc_info=True)
        raise ValueError(f"向量模型初始化失败：{str(e)}") from e
