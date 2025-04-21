"""Testing the image removal from the messages."""

from conatus.models.inputs_outputs.content_parts import (
    UserAIMessageContentImagePart,
    UserAIMessageContentTextPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt

###############################################################################
# IMAGE CONTENT REMOVAL
###############################################################################


def test_remove_image_content_parts_with_no_images() -> None:
    """Test that messages without image content are returned unchanged."""
    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content="text only", role="user"),
        AssistantAIMessage.from_text("assistant message"),
        UserAIMessage(content="more text", role="user"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert filtered == messages


def test_remove_image_content_parts_with_image_parts() -> None:
    """Test that image content parts are removed from messages."""
    image_part = UserAIMessageContentImagePart(
        image_data="http://example.com/image.jpg",
        is_base64=False,
    )
    text_part = UserAIMessageContentTextPart(text="some text")

    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content=[text_part, image_part], role="user"),
        AssistantAIMessage.from_text("assistant message"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1 + 1
    assert isinstance(filtered[0], UserAIMessage)
    assert isinstance(filtered[0].content, list)
    assert len(filtered[0].content) == 1
    assert filtered[0].content[0] == text_part
    assert filtered[1] == messages[1]


def test_remove_image_content_parts_with_linked_to_image() -> None:
    """Test that text parts linked to images are removed."""
    text_part = UserAIMessageContentTextPart(text="some text")
    linked_text_part = UserAIMessageContentTextPart(
        text="linked text",
        linked_to_image=True,
    )

    messages = [
        UserAIMessage(content=[text_part, linked_text_part], role="user"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1
    assert isinstance(filtered[0], UserAIMessage)
    assert isinstance(filtered[0].content, list)
    assert len(filtered[0].content) == 1
    assert filtered[0].content[0] == text_part


def test_remove_image_content_parts_with_empty_content() -> None:
    """Test that messages with empty content after filtering are removed."""
    image_part = UserAIMessageContentImagePart(
        image_data="http://example.com/image.jpg",
        is_base64=False,
    )

    messages: list[UserAIMessage | AssistantAIMessage] = [
        UserAIMessage(content=[image_part], role="user"),
        AssistantAIMessage.from_text("assistant message"),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert len(filtered) == 1
    assert filtered[0] == messages[1]


def test_remove_image_content_parts_with_string_content() -> None:
    """Test that messages with string content are handled correctly."""
    messages = [
        UserAIMessage(content="string content", role="user"),
        UserAIMessage(
            content=[UserAIMessageContentTextPart(text="list content")],
            role="user",
        ),
    ]

    filtered = AIPrompt.remove_image_content_parts(messages)
    assert filtered == messages
