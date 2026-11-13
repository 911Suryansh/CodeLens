from .local_provider import LocalBGEProvider

_provider = None


def get_embedding_provider():
    """Return one shared local embedding model for this process."""
    global _provider

    if _provider is None:
        _provider = LocalBGEProvider(
            model_name="BAAI/bge-small-en-v1.5"
        )

    return _provider