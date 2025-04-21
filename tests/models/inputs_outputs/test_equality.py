"""Test the equality of the inputs and outputs."""

from pydantic import BaseModel

from conatus.actions.decorators import action
from conatus.actions.utils.schema_extraction import (
    generate_pydantic_json_schema_model,
)
from conatus.models.inputs_outputs.messages import (
    UserAIMessage,
)
from conatus.models.inputs_outputs.prompt import AIPrompt, AIToolSpecification

###############################################################################
# AI TOOL SPECIFICATION EQUALITY
###############################################################################


def test_ai_tool_specification_equality() -> None:
    """Test AIToolSpecification.__eq__."""

    # Create a simple Pydantic model for testing
    class TestModel(BaseModel):
        field1: str
        field2: int

    # Create another model with same structure
    class TestModel2(BaseModel):
        field1: str
        field2: int

    # Create another model with different structure
    class DifferentModel(BaseModel):
        field1: str
        field3: bool

    # Test equal specifications
    spec1 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    spec2 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    assert spec1 == spec2

    # Test different names
    spec3 = AIToolSpecification(
        name="different_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=True,
    )
    assert spec1 != spec3

    # Test different strict_mode
    spec4 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel,
        strict_mode=False,
    )
    assert spec1 != spec4

    # Test different models with same structure
    # Still no because the 'title' is different
    spec5 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=TestModel2,
        strict_mode=True,
    )
    assert spec1 != spec5  # Should be equal since models have same structure

    # Test different models with different structure
    spec6 = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=DifferentModel,
        strict_mode=True,
    )
    assert spec1 != spec6

    # Test comparison with non-AIToolSpecification
    assert spec1 != "not a tool spec"
    assert spec1 != 1


###############################################################################
# AI PROMPT EQUALITY
###############################################################################


def test_ai_prompt_equality() -> None:
    """Test that two AIPrompts with same messages and tools are equal."""
    # Create two identical prompts with messages
    message1 = UserAIMessage(content="Hello")
    message2 = UserAIMessage(content="World")
    prompt1 = AIPrompt(messages=[message1, message2])
    prompt2 = AIPrompt(messages=[message1, message2])
    assert prompt1 == prompt2

    # Create two identical prompts with tools
    @action
    def mock_fn() -> None:
        """Mock function for testing."""

    tool_spec = AIToolSpecification(
        name="test_tool",
        json_schema_pydantic_model=generate_pydantic_json_schema_model(
            function_info=mock_fn.function_info,
        ),
        strict_mode=True,
    )
    prompt3 = AIPrompt(messages=[message1], tools=[tool_spec])
    prompt4 = AIPrompt(messages=[message1], tools=[tool_spec])
    assert prompt3 == prompt4

    # Test inequality with different messages
    prompt5 = AIPrompt(messages=[message1])
    assert prompt1 != prompt5

    # Test inequality with different tools
    prompt6 = AIPrompt(messages=[message1], tools=[])
    assert prompt3 != prompt6

    # Test inequality with non-AIPrompt object
    assert prompt1 != "not a prompt"
