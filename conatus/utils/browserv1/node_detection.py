"""Node detection utilities."""
# TODO(lemeb): Remove all the Any references
# CTUS-38

import logging
from pathlib import Path
from typing import Any

import yaml

from conatus.utils.browser import FullBrowser
from conatus.utils.browser.dom.nodes import BoundsType, DOMNode, NodeRef
from conatus.utils.browser.step import Step

logger = logging.getLogger("conatus")


def load_node_ref(directory: str, node_ref_id: str) -> NodeRef:
    """Load a NodeRef from a file and an id.

    Args:
        directory: The directory where the file is located.
        node_ref_id: The id of the NodeRef to load.

    Returns:
        The NodeRef object.

    Raises:
        ValueError: If the NodeRef file couldn't be found.
    """
    n_ref_file = Path(f"{directory}/node_ref.yaml")
    node_refs = yaml.safe_load(Path.open(n_ref_file))  # pyright: ignore[reportAny]
    if node_ref_id not in node_refs:
        msg = (
            "Mismatch between the NodeRef file and the code. "
            f"The code calls for NodeRef {node_ref_id}, "
            f"but we can't find it in the file located at {n_ref_file}."
            "We're aborting the execution."
        )
        logger.critical(msg)
        raise ValueError(msg)
    for attr in NodeRef.__annotations__:
        if attr not in node_refs[node_ref_id]:
            node_refs[node_ref_id][attr] = None
    return NodeRef(**node_refs[node_ref_id])  # pyright: ignore[reportAny]


def node_ref_from_kwargs(arguments: dict[str, Any]) -> NodeRef:  # pyright: ignore[reportExplicitAny]
    """Create a NodeRef from a dictionary of arguments.

    Args:
        arguments: The dictionary of arguments.

    Returns:
        The NodeRef object.
    """
    return NodeRef(
        id=arguments.get("id"),
        href=arguments.get("href"),
        class_name=arguments.get("class"),
        type=arguments.get("type"),
        bounds=arguments.get("bounds"),
        center=arguments.get("center"),
        onclick=arguments.get("onclick"),
    )


def get_node_ref(
    arguments: dict[str, Any],  # pyright: ignore[reportExplicitAny]
) -> tuple[NodeRef, str]:
    """Get the node reference from the arguments.

    For more on the arguments, see the `get_node` function.

    Args:
        arguments: The arguments to get the node reference from.

    Returns:
        A tuple of the node reference and the node reference id.

    Raises:
        ValueError: If no `dir` argument was provided.
    """
    if "node_ref" in arguments:
        node_ref_id = str(arguments.get("node_ref"))
        directory = arguments.get("dir")
        if directory is None:
            msg = (
                "No `dir` argument specified. " "We're aborting the execution."
            )
            logger.critical(msg)
            raise ValueError(msg)
        node_ref = load_node_ref(directory, node_ref_id)  # pyright: ignore[reportAny]
        logger.debug(f"Trying to retrieve node with ref {node_ref_id}")
    else:
        node_ref_id = "no node_ref_id"
        directory = "no dir specified"
        logger.debug(f"Trying to retrieve node with ref {arguments}.")
        node_ref = node_ref_from_kwargs(arguments)
    return node_ref, node_ref_id


def match_node_deterministically(
    node_ref: NodeRef,
    step: Step,
) -> tuple[list[DOMNode], str, bool]:
    """Match the node deterministically.

    We iterate over the attributes of the NodeRef class. The order
    of the attributes is the decreasing importance of the attributes
    as matching criteria.
    The loop is going to try to match the node ref to other nodes
    deterministically. If it fails, we will use bounds data to try
    match the closest corresponding node. To avoid a second loop,
    we do some ground work with `fallback_nodes`, which collects
    the candidate notes for the probabilistic run. Because the
    most important criteria always come first, we try to get the
    candidates for the fallback nodes only once.

    Args:
        node_ref: The node reference to match.
        step: The Step object.

    Returns:
        A tuple of the fallback nodes, the fallback attribute, and
        whether we found a winning node.
    """
    fallback_nodes: list[DOMNode] = []
    no_fallback_yet = True
    fallback_attr: str = ""
    is_winning = False
    # NOTE: Right now there's no type checking at play because model_dump
    # compresses everything. Might be worthwhile to find another way to do this.
    for attr, value in node_ref.model_dump().items():  # pyright: ignore[reportAny]
        logger.debug(f"Trying {attr} == {value}...")
        if value is None:
            logger.debug(f"No value for {attr}, continuing...")
            continue
        found_nodes: list[DOMNode] = []
        for node in step.nodes:
            other_node_ref = node.node_ref.model_dump()
            if other_node_ref.get(attr) == value:
                found_nodes.append(node)
                if no_fallback_yet:
                    fallback_nodes.append(node)
                    no_fallback_yet = False
                    fallback_attr = attr
        if len(found_nodes) == 1:
            fallback_nodes = found_nodes
            is_winning = True
        if len(found_nodes) > 1:
            logger.debug(f"Found {len(found_nodes)} nodes.")
            logger.debug(f"Bounds of the first node: {found_nodes[0].bounds}.")
        else:
            logger.debug("Uh oh! No node found. Continuing...")
    return fallback_nodes, fallback_attr, is_winning


def match_node_probabilistically(
    bounds: BoundsType,
    fallback_nodes: list[DOMNode],
    max_distance: int,
) -> tuple[int, DOMNode | None]:
    """Match the node probabilistically.

    We try to match the node with the bounds data. We calculate the
    distance between the bounds of the node reference and the bounds
    of the fallback nodes. We return the maximum distance and the
    winning node.

    Args:
        bounds: The bounds of the node reference.
        fallback_nodes: The fallback nodes.
        max_distance: The maximum distance to tolerate.

    Returns:
        A tuple of the maximum distance and the winning node.
    """
    winning_node: DOMNode | None = None
    for found_node in fallback_nodes:
        if found_node.bounds is None:
            continue
        bounds1, bounds2 = found_node.bounds, bounds
        distance = int(
            sum(abs(b1 - b2) for b1, b2 in zip(bounds1, bounds2, strict=False))
        )
        if distance < max_distance:
            max_distance = distance
            winning_node = found_node
    return max_distance, winning_node


def get_node(
    browser: FullBrowser,
    arguments: dict[str, Any],  # pyright: ignore[reportExplicitAny]
    maximum_tolerable_distance: int = 100,
    on: str | None = None,
) -> DOMNode:
    """Get a node from the browser from a set of arguments.

    This is meant to disambiguate the node to click on. It will try to
    match the node with the arguments provided. If it fails, it will
    try to match the node with the bounds data. If it fails, it will
    raise an error.

    How do you pass enough information to match the node? Three ways:

    1. **You pass a `llm_id` argument.** This is the most reliable way to
        match the node. But it only works at write-time, when the AI agent
        is involved.
    2. **You pass a `node_ref` argument.** This is what happens at execute-time,
        when the AI agent is not involved. The `node_ref` argument is a string
        that gives the id of the node reference to use. The `dir` argument
        is the directory where the node reference is stored, and it should also
        be passed.
    3. **You pass the arguments directly.** This is the least reliable way to
        match the node. It's mostly used during testing.

    We might modify this function in the future to make the interface more
    stable and less "hacky". You are warned.

    Args:
        browser: The browser object.
        arguments: The arguments to match the node.
        maximum_tolerable_distance: The maximum distance to tolerate.
        on: The type of element to get.

    Returns:
        The DOMNode object.

    Raises:
        ValueError: If no node is found, if there's no PageInfo to use, or
            if arguments["llm_id"] is not a number.
    """
    winning_node: DOMNode | None = None
    step = browser.current_step
    # Get node at write time
    if "llm_id" in arguments:
        if not isinstance(arguments["llm_id"], float | int):
            msg = (
                "The `llm_id` argument should be a float or an int. "
                "We're aborting the execution because of this."
                f"Arguments: {arguments}."
            )
            logger.critical(msg)
            raise ValueError(msg)
        llm_id = int(arguments["llm_id"])
        if on == "clickables":
            return step.clickable_elements[llm_id]
        if on == "inputables":
            return step.input_elements[llm_id]
        msg = (
            "No `on` argument specified, even though you "
            "passed an `llm_id`. We're aborting the execution."
        )
        logger.critical(msg)
        raise ValueError(msg)

    node_ref, node_ref_id = get_node_ref(arguments)
    fallback_nodes, fallback_attr, is_winning = match_node_deterministically(
        node_ref, step
    )
    if is_winning:
        winning_node = fallback_nodes[0]
        logger.debug(
            f"Found a winning node: {winning_node}; "
            f"{winning_node.attributes}."
        )
        return winning_node
    if not fallback_nodes:
        msg = "No fallback nodes found. We're aborting the execution."
        logger.critical(msg)
        raise ValueError(msg)
    if not node_ref.bounds:
        msg = "No bounds found. We cannot match probabilistically. "
        logger.critical(msg)
        raise ValueError(msg)
    logger.debug(
        f"Trying probabilistically with {len(fallback_nodes)} nodes "
        f"and attribute {fallback_attr}. Bounds are {node_ref.bounds}."
    )
    max_distance, winning_node = match_node_probabilistically(
        node_ref.bounds, fallback_nodes, maximum_tolerable_distance
    )
    if max_distance == maximum_tolerable_distance or not winning_node:
        logger.critical(
            "We couldn't find a node close enough to click on. "
            "We're aborting the execution. "
            "Maybe the website changed since the recipe generation. "
            f"Node ref: {node_ref_id}; "
            f"distance: {max_distance}; url: {step.page_url}."
        )
        err = "No nodes found."
        raise ValueError(err)
    logger.debug(
        f"Found a node: {winning_node}; {winning_node.attributes}; "
        f"distance: {max_distance}."
    )
    return winning_node
