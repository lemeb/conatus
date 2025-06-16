"""Tests functionality that modifies `Action` classes, such as `with_config`."""

from conatus.actions.action import (
    Action,
    TypedAction,
    WithConfigDescriptor,
)


class ConfigTestAction(Action):
    """Test action class for configuration testing."""

    desc: str = "Original description"
    custom_attr: str = "Original value"

    @Action.function
    def test_action(self, x: int) -> int:
        """Test action that returns the input.

        Returns:
            The input value.
        """
        return x + (1 if self.custom_attr.startswith("Modified value") else 0)


class ConfigTestTypedAction(TypedAction[[int], int]):
    """Test typed action class for configuration testing."""

    desc: str = "Original typed description"
    custom_attr: str = "Original typed value"

    @Action.function
    def test_typed_action(self, x: int) -> int:
        """Test action that returns the input.

        Returns:
            The input value.
        """
        return x + (
            1 if self.custom_attr.startswith("Modified typed value") else 0
        )


def test_with_config_class_level() -> None:
    """Test class-level configuration changes."""
    # Modify the class configuration
    ModifiedAction = ConfigTestAction.with_config(  # noqa: N806
        desc="New description200", custom_attr="Modified value200"
    )
    assert ConfigTestAction._changes == {}  # pyright: ignore[reportPrivateUsage]
    # Original class should remain unchanged
    assert ConfigTestAction.desc == "Original description"
    assert ConfigTestAction.custom_attr == "Original value"

    # New class should have modified values
    assert ModifiedAction.desc == "New description200"
    assert ModifiedAction.custom_attr == "Modified value200"

    # Test that the modified configuration affects execution
    val = 5
    assert ConfigTestAction(val) == val  # type: ignore[comparison-overlap]
    assert ModifiedAction(val) == val + 1  # type: ignore[comparison-overlap]

    assert ModifiedAction._changes == {  # pyright: ignore[reportPrivateUsage]
        "desc": "New description200",
        "custom_attr": "Modified value200",
    }


def test_with_config_instance_level() -> None:
    """Test instance-level configuration changes."""
    # Create instances
    original_instance = ConfigTestAction(direct_execute=False)
    modified_instance = original_instance.with_config(
        desc="Instance description", custom_attr="Modified value"
    )

    # Original instance should remain unchanged
    assert original_instance.desc == "Original description"
    assert original_instance.custom_attr == "Original value"
    assert original_instance._changes == {}  # pyright: ignore[reportPrivateUsage]

    # Modified instance should have new values
    assert modified_instance.desc == "Instance description"
    assert modified_instance.custom_attr == "Modified value"
    assert modified_instance._changes == {  # pyright: ignore[reportPrivateUsage]
        "desc": "Instance description",
        "custom_attr": "Modified value",
    }

    # Test that the modified configuration affects execution
    val = 5
    assert original_instance(val) == val
    assert modified_instance(val) == val + 1


def test_with_config_typed_action_class_level() -> None:
    """Test class-level configuration changes for TypedAction."""
    # Modify the class configuration
    ModifiedTypedAction = ConfigTestTypedAction.with_config(  # noqa: N806
        desc="New typed description",
        custom_attr="Modified typed value, mon ami",
    )

    # Original class should remain unchanged
    assert ConfigTestTypedAction.desc == "Original typed description"
    assert ConfigTestTypedAction.custom_attr == "Original typed value"

    assert ConfigTestTypedAction._changes == {}  # pyright: ignore[reportPrivateUsage]

    # New class should have modified values
    assert ModifiedTypedAction.desc == "New typed description"
    assert ModifiedTypedAction.custom_attr == "Modified typed value, mon ami"

    assert ModifiedTypedAction._changes == {  # pyright: ignore[reportPrivateUsage]
        "desc": "New typed description",
        "custom_attr": "Modified typed value, mon ami",
    }

    # Test that the modified configuration affects execution
    val = 5
    assert ConfigTestTypedAction(val) == val  # type: ignore[comparison-overlap]
    assert ModifiedTypedAction(val) == val + 1  # type: ignore[comparison-overlap]


def test_with_config_typed_action_instance_level() -> None:
    """Test instance-level configuration changes for TypedAction."""
    # Create instances
    original_instance = ConfigTestTypedAction(direct_execute=False)
    modified_instance = original_instance.with_config(
        desc="Instance typed description",
        custom_attr="Modified typed value, my friend",
    )

    # Original instance should remain unchanged
    assert original_instance.desc == "Original typed description"
    assert original_instance.custom_attr == "Original typed value"
    assert ConfigTestTypedAction.custom_attr == "Original typed value"
    assert original_instance._changes == {}  # pyright: ignore[reportPrivateUsage]

    # Modified instance should have new values
    assert modified_instance.desc == "Instance typed description"
    assert modified_instance.custom_attr == "Modified typed value, my friend"
    assert ConfigTestTypedAction.custom_attr == "Original typed value"
    assert modified_instance._changes == {  # pyright: ignore[reportPrivateUsage]
        "desc": "Instance typed description",
        "custom_attr": "Modified typed value, my friend",
    }

    # Test that the modified configuration affects execution
    val = 5
    assert original_instance(val) == val
    assert modified_instance(val) == val + 1


def test_with_config_chaining() -> None:
    """Test chaining multiple with_config calls."""
    # Test class-level chaining
    ModifiedAction = ConfigTestAction.with_config(  # noqa: N806
        desc="First modification"
    ).with_config(custom_attr="Second modification")

    assert ConfigTestAction.desc == "Original description"
    assert ConfigTestAction.custom_attr == "Original value"
    assert ModifiedAction.desc == "First modification"
    assert ModifiedAction.custom_attr == "Second modification"

    # Test instance-level chaining
    instance = (
        ConfigTestAction(direct_execute=False)
        .with_config(desc="First instance mod")
        .with_config(custom_attr="Second instance mod")
    )

    assert ConfigTestAction.desc == "Original description"
    assert ConfigTestAction.custom_attr == "Original value"
    assert ConfigTestAction._changes == {}  # pyright: ignore[reportPrivateUsage]
    assert instance.desc == "First instance mod"
    assert instance.custom_attr == "Second instance mod"

    second_instance = instance.with_config(desc="Third instance mod")
    assert instance.desc == "First instance mod"
    assert second_instance.desc == "Third instance mod"


def test_with_config_type_preservation() -> None:
    """Test that with_config preserves the original class type."""
    # Test with regular Action
    ModifiedAction = ConfigTestAction.with_config(desc="New desc")  # noqa: N806
    assert isinstance(ModifiedAction(direct_execute=False), ConfigTestAction)

    # Test with TypedAction
    ModifiedTypedAction = ConfigTestTypedAction.with_config(desc="New desc")  # noqa: N806
    assert isinstance(
        ModifiedTypedAction(direct_execute=False), ConfigTestTypedAction
    )


def test_with_config_execution_modes() -> None:
    """Test that with_config works correctly with different execution modes."""
    # Test direct execution after with_config
    ModifiedAction = ConfigTestAction.with_config(custom_attr="Modified value")  # noqa: N806
    val = 5
    assert ModifiedAction(val) == val + 1  # type: ignore[comparison-overlap]

    # Test explicit execution after with_config
    instance = ModifiedAction(direct_execute=False)
    assert instance.execute(val) == val + 1

    # Test callable instance after with_config
    assert instance(val) == val + 1


def custom_config_args(
    desc: str | None = None,
    custom_attr: str | None = None,
    another_custom_attr: str | None = None,
) -> None:  # pragma: no cover
    """Custom configuration arguments."""
    _ = desc, custom_attr, another_custom_attr


class ConfigTestTypedActionWithCustomWithConfig(ConfigTestTypedAction):
    with_config = (  # pyright: ignore[reportUnannotatedClassAttribute, reportIncompatibleUnannotatedOverride]
        WithConfigDescriptor(custom_config_args)  # type: ignore[assignment]
    )


def test_with_config_custom_with_config() -> None:
    """Test with_config with a custom WithConfigDescriptor."""
    # Modify the class configuration
    ModifiedTypedAction = ConfigTestTypedActionWithCustomWithConfig.with_config(  # noqa: N806
        desc="New typed description", custom_attr="Modified typed value, OK?"
    )
    # Original class should remain unchanged
    assert (
        ConfigTestTypedActionWithCustomWithConfig.desc
        == "Original typed description"
    )
    assert (
        ConfigTestTypedActionWithCustomWithConfig.custom_attr
        == "Original typed value"
    )
    # New class should have modified values
    assert ModifiedTypedAction.desc == "New typed description"
    assert ModifiedTypedAction.custom_attr == "Modified typed value, OK?"
    # Test that the modified configuration affects execution
    val = 5
    assert ConfigTestTypedActionWithCustomWithConfig(val) == val  # type: ignore[comparison-overlap]
    assert ModifiedTypedAction(val) == val + 1  # type: ignore[comparison-overlap]


def test_class_with_config_inplace() -> None:
    """Test that with_config modifies the class in-place."""
    # Modify the class configuration
    ModifiedAction = ConfigTestAction.with_config(  # noqa: N806
        desc="New description300", custom_attr="Modified value300", inplace=True
    )
    # Original class should be modified
    assert ConfigTestAction.desc == "New description300"
    assert ConfigTestAction.custom_attr == "Modified value300"
    assert ModifiedAction.desc == "New description300"
    assert ModifiedAction.custom_attr == "Modified value300"
    assert ModifiedAction._changes == {  # pyright: ignore[reportPrivateUsage]
        "desc": "New description300",
        "custom_attr": "Modified value300",
    }


def test_instance_with_config_inplace() -> None:
    """Test that with_config modifies the instance in-place."""
    # Create instances
    original_instance = ConfigTestAction(direct_execute=False)
    _ = original_instance.with_config(
        desc="Instance description", custom_attr="Modified value", inplace=True
    )
    # Original instance should be modified
    assert original_instance.desc == "Instance description"
    assert original_instance.custom_attr == "Modified value"


def test_retrievability_instructions() -> None:
    """Test that retrievability instructions are correctly generated."""
    cfg_class_2 = ConfigTestTypedAction.with_config(
        desc="Absolutely brand new description"
    )
    cfg_original_inst = ConfigTestTypedAction(direct_execute=False)
    retrievability_instructions_original = (
        cfg_original_inst.get_maybe_recipe_retrievability_instructions()
    )
    assert retrievability_instructions_original is not None
    assert retrievability_instructions_original.to_python_lines() == (
        "from tests.action_core.test_action_modifiers import "
        "ConfigTestTypedAction",
        None,
    )

    cfg_act_inst = cfg_class_2(direct_execute=False)
    retrievability_instructions = (
        cfg_act_inst.get_maybe_recipe_retrievability_instructions()
    )
    assert retrievability_instructions is not None
    assert retrievability_instructions.to_python_lines() == (
        # Line 1
        "from tests.action_core.test_action_modifiers import"
        " ConfigTestTypedAction",
        # Line 2
        "ConfigTestTypedAction = "
        "ConfigTestTypedAction.with_config(desc="
        '"Absolutely brand new description")',
    )
