"""Common functions across the AI models."""

from conatus.models.open_ai import OpenAIModel


def get_model(model: str | OpenAIModel | None) -> OpenAIModel:
    """Get the model.

    Args:
        model: The model to get.

    Returns:
        The model.
    """
    match model:
        case str():
            return OpenAIModel(model_name=model)
        case OpenAIModel():
            return model
        case None:  # pragma: no branch
            return OpenAIModel()
