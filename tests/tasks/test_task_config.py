from conatus_core.tasks.config import ConsolidatedTaskConfig, TaskConfig


def test_task_config_can_be_instantiated() -> None:
    task_config = TaskConfig()
    assert task_config.keys() == set()


def test_consolidated_task_config_can_be_instantiated() -> None:
    consolidated_task_config = ConsolidatedTaskConfig(TaskConfig())
    assert consolidated_task_config.preferred_model == "openai:gpt-4o"


def test_consolidated_can_be_instantiated_with_user_provided_config() -> None:
    user_provided_config = TaskConfig(preferred_model="openai:gpt-4o")
    consolidated_task_config = ConsolidatedTaskConfig(user_provided_config)
    assert consolidated_task_config.preferred_model == "openai:gpt-4o"


def test_consolidated_can_be_instantiated_with_user_provided_dict() -> None:
    user_provided_config = {"preferred_model": "openai:gpt-o1"}
    consolidated_task_config = ConsolidatedTaskConfig(user_provided_config)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
    assert consolidated_task_config.preferred_model == "openai:gpt-o1"


def test_consolidated_hierarchy_user_provided_config_is_used_first() -> None:
    user_provided_config = {"preferred_model": "openai:gpt-o1"}
    consolidated_task_config = ConsolidatedTaskConfig(user_provided_config)  # type: ignore[arg-type] # pyright: ignore[reportArgumentType]
    assert consolidated_task_config.preferred_model == "openai:gpt-o1"

    consolidated_task_config.add_default_values(
        preferred_model="openai:gpt-4o-mini"
    )
    assert consolidated_task_config.preferred_model == "openai:gpt-o1"


def test_consolidated_hierarchy_system_defaults_are_used_last() -> None:
    consolidated_task_config = ConsolidatedTaskConfig(TaskConfig())
    assert consolidated_task_config.preferred_model == "openai:gpt-4o"

    consolidated_task_config.add_default_values(
        preferred_model="openai:gpt-4o-mini"
    )
    assert consolidated_task_config.preferred_model == "openai:gpt-4o-mini"

    # And now we test that even if preferred_model is in appearance
    # the same, it's not because it depends on whether the config
    # is provided by the user or by the system.
    consolidated_task_config2 = ConsolidatedTaskConfig(
        TaskConfig({"preferred_model": "openai:gpt-4o"})
    )
    assert consolidated_task_config2.preferred_model == "openai:gpt-4o"

    consolidated_task_config2.add_default_values(
        preferred_model="openai:gpt-4o-mini"
    )
    assert consolidated_task_config2.preferred_model == "openai:gpt-4o"


def test_hierarchy_means_no_accidental_overrides() -> None:
    consolidated_task_config = ConsolidatedTaskConfig(TaskConfig())
    consolidated_task_config.add_default_values(
        preferred_model="openai:gpt-4o-mini"
    )
    assert consolidated_task_config.preferred_model == "openai:gpt-4o-mini"

    consolidated_task_config.add_default_values(preferred_model="openai:gpt-4o")
    assert consolidated_task_config.preferred_model == "openai:gpt-4o-mini"
    consolidated_task_config.add_default_values(preferred_model="openai:gpt-o1")
    assert consolidated_task_config.preferred_model == "openai:gpt-4o-mini"
