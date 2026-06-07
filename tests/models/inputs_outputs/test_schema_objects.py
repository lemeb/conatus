"""Test the schema objects."""

import sys
from dataclasses import dataclass
from typing import Annotated

import pytest
from pydantic import BaseModel

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import (
    AssistantAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import AIResponse
from conatus.models.inputs_outputs.tool_calls import (
    AIToolCall,
)
from conatus_common._types import ParamType

if sys.version_info >= (3, 12):
    from typing import TypedDict
else:  # pragma: no cover
    from typing_extensions import (  # pyright: ignore[reportUnreachable]
        TypedDict,
    )


@dataclass
class CoffeeShopMenuItemDC:
    name: str
    price: float


coffee_shop_item_dataclass = CoffeeShopMenuItemDC(name="latte", price=3.5)


class CoffeeShopMenuItemTypedDict(TypedDict):
    name: str
    price: float


coffee_shop_item_typeddict: CoffeeShopMenuItemTypedDict = {
    "name": "latte",
    "price": 3.5,
}


class CoffeeShopMenuItemBaseModel(BaseModel):
    name: str
    price: float


coffee_shop_item_base_model = CoffeeShopMenuItemBaseModel(
    name="latte", price=3.5
)


@pytest.mark.parametrize(
    ("coffee_shop_type", "expected_item"),
    [
        pytest.param(
            CoffeeShopMenuItemDC, coffee_shop_item_dataclass, id="dataclass"
        ),
        pytest.param(
            CoffeeShopMenuItemTypedDict,
            coffee_shop_item_typeddict,
            id="typed_dict",
        ),
        pytest.param(
            CoffeeShopMenuItemBaseModel,
            coffee_shop_item_base_model,
            id="base_model",
        ),
    ],
)
def test_schema_object_conversion(
    coffee_shop_type: type, expected_item: ParamType
) -> None:
    prompt: AIPrompt = AIPrompt(
        user="Generate a menu item",
        output_schema=coffee_shop_type,
    )
    valid_responses: list[AssistantAIMessage] = [
        # Valid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"name": "latte", "price": 3.5}',
                ),
            ],
        ),
        # Valid JSON with text indented, why not
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"name":\n "latte",\n "price": 3.5}',
                ),
            ],
        ),
        # Valid JSON as multiple text parts
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text="{'name': 'latte',",
                ),
                AssistantAIMessageContentTextPart(
                    text='"price": 3.5}',
                ),
            ],
        ),
        # Valid JSON as tool call
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments='{"name": "latte", "price": 3.5}',
                        could_be_structured_output=True,
                    ),
                )
            ],
        ),
    ]
    invalid_responses: list[AssistantAIMessage] = [
        # Invalid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item": "latte", "price": "3.5"}',
                ),
            ],
        ),
        # Valid JSON, but tool call is not structured output
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments='{"name": "latte", "price": 3.5}',
                        could_be_structured_output=False,
                    ),
                )
            ],
        ),
    ]
    for valid_response in valid_responses:
        response: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
        )
        assert response.structured_output == expected_item

    for invalid_response in invalid_responses:
        response2: AIResponse = AIResponse(
            prompt=prompt,
            message_received=invalid_response,
        )
        assert response2.structured_output is None


@pytest.mark.parametrize(
    ("coffee_shop_type", "expected_item"),
    [
        pytest.param(
            list[CoffeeShopMenuItemDC],
            [coffee_shop_item_dataclass],
            id="dataclass",
        ),
        pytest.param(
            list[CoffeeShopMenuItemTypedDict],
            [coffee_shop_item_typeddict],
            id="typed_dict",
        ),
        pytest.param(
            list[CoffeeShopMenuItemBaseModel],
            [coffee_shop_item_base_model],
            id="base_model",
        ),
    ],
)
def test_schema_list_conversion(
    coffee_shop_type: type, expected_item: ParamType
) -> None:
    prompt: AIPrompt = AIPrompt(
        user="Generate a menu item",
        output_schema=coffee_shop_type,
    )
    valid_responses: list[AssistantAIMessage] = [
        # Valid JSON as text
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item":[{"name": "latte", "price": 3.5}]}',
                ),
            ],
        ),
        # Valid JSON with text indented, why not
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text='{"item":\n[{"name":\n "latte",\n "price": 3.5}]}',
                ),
            ],
        ),
        # Valid JSON as multiple text parts
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentTextPart(
                    text="{'item': [{'name': 'latte', ",
                ),
                AssistantAIMessageContentTextPart(
                    text="'price': 3.5}]}",
                ),
            ],
        ),
        # Valid JSON as tool call
        AssistantAIMessage(
            content=[
                AssistantAIMessageContentToolCallPart(
                    tool_call=AIToolCall(
                        name="name_should_not_matter",
                        returned_arguments=(
                            '{"item":[{"name": "latte", "price": 3.5}]}'
                        ),
                        could_be_structured_output=True,
                    )
                )
            ],
        ),
    ]
    for valid_response in valid_responses:
        response: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
        )
        assert response.structured_output is None

    for valid_response in valid_responses:
        response2: AIResponse = AIResponse(
            prompt=prompt,
            message_received=valid_response,
            output_schema_was_converted_to_item_object=True,
        )
        assert response2.structured_output == expected_item


def test_schema_none_conversion() -> None:
    prompt: AIPrompt = AIPrompt(  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[None, "hey"],  # pyright: ignore[reportArgumentType]
    )
    msg = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text='{"item": null}',
            ),
        ],
    )
    response: AIResponse = AIResponse(
        prompt=prompt,
        message_received=msg,
        output_schema_was_converted_to_item_object=True,
    )
    assert response.structured_output is None


def test_schema_none_conversion_with_text_null_fails() -> None:
    prompt: AIPrompt = AIPrompt(  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[None, "hey"],  # pyright: ignore[reportArgumentType]
    )
    msg2 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text="null",
            ),
        ],
    )
    with pytest.raises(
        ValueError, match="The structured output was None after validation"
    ):
        _ = AIResponse(
            prompt=prompt,
            message_received=msg2,
            output_schema_was_converted_to_item_object=False,
        )


def test_schema_primitive_conversion() -> None:
    prompt: AIPrompt[int] = AIPrompt[int](  # type: ignore[call-overload]
        user="Generate a menu item",
        output_schema=Annotated[int, "hey"],  # pyright: ignore[reportArgumentType]
    )
    number = 2
    msg = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text='{"item":' + str(number) + "}",
            ),
        ],
    )
    response: AIResponse[int] = AIResponse(
        prompt=prompt,
        message_received=msg,
        output_schema_was_converted_to_item_object=True,
    )
    assert response.structured_output == number

    msg2 = AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=str(number),
            ),
        ],
    )
    response2: AIResponse[int] = AIResponse(
        prompt=prompt,
        message_received=msg2,
        output_schema_was_converted_to_item_object=False,
    )
    assert response2.structured_output == number
