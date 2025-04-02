"""Fixtures for Google."""

import json
from dataclasses import dataclass

from google.genai import (  # type: ignore[import-untyped] # pyright: ignore[reportMissingTypeStubs]
    types,
)

from conatus.models.inputs_outputs.content_parts import (
    AssistantAIMessageContentTextPart,
    AssistantAIMessageContentToolCallPart,
)
from conatus.models.inputs_outputs.messages import AssistantAIMessage
from conatus.models.inputs_outputs.prompt import AIPrompt
from conatus.models.inputs_outputs.response import (
    AIResponse,
)
from conatus.models.inputs_outputs.tool_calls import AIToolCall
from conatus.models.inputs_outputs.usage import CompletionUsage

################################################################################
# UTILS
################################################################################

# Functions from the Google Gemini documentation


def power_disco_ball_impl(*, power: bool) -> dict[str, str]:
    """Powers the spinning disco ball.

    Args:
        power: Whether to turn the disco ball on or off.

    Returns:
        A status dictionary indicating the current state.
    """
    return {"status": f"Disco ball powered {'on' if power else 'off'}"}


def start_music_impl(*, energetic: bool, loud: bool) -> dict[str, str]:
    """Play some music matching the specified parameters.

    Args:
        energetic: Whether the music is energetic or not.
        loud: Whether the music is loud or not.

    Returns:
        A dictionary containing the music settings.
    """
    music_type = "energetic" if energetic else "chill"
    volume = "loud" if loud else "quiet"
    return {"music_type": music_type, "volume": volume}


def dim_lights_impl(brightness: float) -> dict[str, float]:
    """Dim the lights.

    Args:
        brightness: The brightness of the lights, 0.0 is off, 1.0 is full.

    Returns:
        A dictionary containing the new brightness setting.
    """
    return {"brightness": brightness}


################################################################################
# RAW RESPONSES
################################################################################

google_conv_0_system = (
    "Every time you use a function call, please write down why you're doing "
    "it so we can follow"
)
google_conv_0_user = "Do everything you need to this place into party!"
google_conv_0_tools = [
    {
        "name": "power_disco_ball_impl",
        "description": "Powers the spinning disco ball.",
        "parameters": {
            "properties": {
                "power": {
                    "description": (
                        "(type: bool) Whether to turn the disco ball on or off."
                    ),
                    "title": "Power",
                    "type": "boolean",
                }
            },
            "required": ["power"],
            "type": "object",
        },
    },
    {
        "name": "start_music_impl",
        "description": "Play some music matching the specified parameters.",
        "parameters": {
            "properties": {
                "energetic": {
                    "description": (
                        "(type: bool) Whether the music is energetic or not."
                    ),
                    "title": "Energetic",
                    "type": "boolean",
                },
                "loud": {
                    "description": "(type: bool) Whether"
                    " the music is loud or not.",
                    "title": "Loud",
                    "type": "boolean",
                },
            },
            "required": ["energetic", "loud"],
            "type": "object",
        },
    },
    {
        "name": "dim_lights_impl",
        "description": "Dim the lights.",
        "parameters": {
            "properties": {
                "brightness": {
                    "title": "Brightness",
                    "description": "(type: float) The brightness "
                    "of the lights, 0.0 is off, 1.0 is full.",
                    "type": "number",
                }
            },
            "required": ["brightness"],
            "type": "object",
        },
    },
]

google_conv_0_call_args = {
    "messages": [
        {
            "parts": [
                {
                    "video_metadata": None,
                    "thought": None,
                    "code_execution_result": None,
                    "executable_code": None,
                    "file_data": None,
                    "function_call": None,
                    "function_response": None,
                    "inline_data": None,
                    "text": google_conv_0_user,
                }
            ],
            "role": "user",
        }
    ],
    "model_name": "gemini-2.0-flash",
    "tools": google_conv_0_tools,
    "output_schema": None,
    "config_kwargs": {
        "system_instruction": google_conv_0_system,
        "tools": google_conv_0_tools,
        "automatic_function_calling": {"disable": True},
    },
}

google_conv_0_prompt = AIPrompt(
    google_conv_0_user,
    system=google_conv_0_system,
    actions=[power_disco_ball_impl, start_music_impl, dim_lights_impl],
)


google_conv_0_raw_response = {
    "candidates": [
        {
            "content": {
                "parts": [
                    {
                        "video_metadata": None,
                        "thought": None,
                        "code_execution_result": None,
                        "executable_code": None,
                        "file_data": None,
                        "function_call": None,
                        "function_response": None,
                        "inline_data": None,
                        "text": (
                            "Okay, let's get this party started! I'll turn on "
                            "the disco ball, get some energetic and loud music "
                            "playing, and dim the lights.\n\n"
                        ),
                    },
                    {
                        "video_metadata": None,
                        "thought": None,
                        "code_execution_result": None,
                        "executable_code": None,
                        "file_data": None,
                        "function_call": {
                            "id": None,
                            "args": {"power": True},
                            "name": "power_disco_ball_impl",
                        },
                        "function_response": None,
                        "inline_data": None,
                        "text": None,
                    },
                    {
                        "video_metadata": None,
                        "thought": None,
                        "code_execution_result": None,
                        "executable_code": None,
                        "file_data": None,
                        "function_call": {
                            "id": None,
                            "args": {"energetic": True, "loud": True},
                            "name": "start_music_impl",
                        },
                        "function_response": None,
                        "inline_data": None,
                        "text": None,
                    },
                    {
                        "video_metadata": None,
                        "thought": None,
                        "code_execution_result": None,
                        "executable_code": None,
                        "file_data": None,
                        "function_call": {
                            "id": None,
                            "args": {"brightness": 0.5},
                            "name": "dim_lights_impl",
                        },
                        "function_response": None,
                        "inline_data": None,
                        "text": None,
                    },
                ],
                "role": "model",
            },
            "citation_metadata": None,
            "finish_message": None,
            "token_count": None,
            "finish_reason": "STOP",
            "avg_logprobs": -0.0021720894358374858,
            "grounding_metadata": None,
            "index": None,
            "logprobs_result": None,
            "safety_ratings": None,
        }
    ],
    "create_time": None,
    "response_id": None,
    "model_version": "gemini-2.0-flash",
    "prompt_feedback": None,
    "usage_metadata": {
        "cache_tokens_details": None,
        "cached_content_token_count": None,
        "candidates_token_count": 22,
        "candidates_tokens_details": [{"modality": "TEXT", "token_count": 22}],
        "prompt_token_count": 180,
        "prompt_tokens_details": [{"modality": "TEXT", "token_count": 180}],
        "thoughts_token_count": None,
        "tool_use_prompt_token_count": None,
        "tool_use_prompt_tokens_details": None,
        "total_token_count": 202,
    },
    "automatic_function_calling_history": None,
    "parsed": None,
}
google_conv_0_raw_response_as_bm = types.GenerateContentResponse(
    **google_conv_0_raw_response  # pyright: ignore[reportArgumentType]
)

google_conv_0_ai_response = AIResponse(
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=(
                    "Okay, let's get this party started! I'll turn on "
                    "the disco ball, get some energetic and loud music "
                    "playing, and dim the lights.\n\n"
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id=None,
                    name="power_disco_ball_impl",
                    returned_arguments=json.dumps({"power": True}),
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id=None,
                    name="start_music_impl",
                    returned_arguments=json.dumps(
                        {"energetic": True, "loud": True}
                    ),
                )
            ),
            AssistantAIMessageContentToolCallPart(
                tool_call=AIToolCall(
                    call_id=None,
                    name="dim_lights_impl",
                    returned_arguments=json.dumps({"brightness": 0.5}),
                )
            ),
        ]
    ),
    usage=CompletionUsage(
        model_name="gemini-2.0-flash",
        prompt_tokens=180,
        completion_tokens=22,
        total_tokens=202,
        usage_was_never_given=False,
        always_override_previous_usage=True,
    ),
    prompt=google_conv_0_prompt,
    output_schema_was_converted_to_item_object=False,
)


google_conv1_stream_response = [
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": "Okay",
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                ", I can calculate the sum of the first 50 "
                                "prime numbers. Here"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                "'s my plan:\n\n1. "
                                " **Generate Prime Numbers:** I'"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                "ll create a function to generate prime "
                                "numbers. This function will start checking "
                                "numbers from 2 onwards, and for each number, "
                                "it will check if it's divisible by"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                " any number smaller than itself. If not, "
                                "it's a prime number, and I'll add it to a "
                                "list. I'll continue until I have a list"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                " of 50 prime numbers.\n2.  **Calculate the "
                                "Sum:** Once I have the list of the first 50 "
                                "prime numbers, I'll calculate their sum.\n3.  "
                                "**Present the Result:** Finally, I'll"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                " display the sum.\n\n"
                                "Here's the Python code:\n\n"
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": {
                                "code": (
                                    "def is_prime(n):\n    if n <= 1:\n"
                                    "     return False\n    for i in "
                                    "range(2, int(n**0.5) + 1):\n        if "
                                    "n % i == 0:\n            return False"
                                    "\n    "
                                    "return True\n\nprimes = []\nnum = 2\n"
                                    "while "
                                    "len(primes) < 50:\n    if is_prime(num):\n"
                                    "        primes.append(num)\n  "
                                    "  num += 1\n\n"
                                    "sum_of_primes = sum(primes)\n"
                                    "print(f'{primes=}')\nprint(f'{sum_of_primes=}')\n"
                                ),
                                "language": types.Language.PYTHON,
                            },
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": None,
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": {
                    "citations": [
                        {
                            "end_index": 917,
                            "license": None,
                            "publication_date": None,
                            "start_index": 641,
                            "title": None,
                            "uri": "https://ithelp.ithome.com.tw/articles/10345598",
                        }
                    ]
                },
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": {
                                "outcome": types.Outcome.OUTCOME_OK,
                                "output": (
                                    "primes=[2, 3, 5, 7, 11, 13, 17, 19, 23, "
                                    "29, 31, 37, 41, 43, 47, 53, 59, 61, "
                                    "67, 71, 73, 79, 83, 89, 97, 101, 103, "
                                    "107, 109, 113, 127, 131, 137, 139, 149, "
                                    "151, 157, 163, 167, 173, 179, 181, 191, "
                                    "193, 197, 199, 211, 223, 227, 229]"
                                    "\nsum_of_primes=5117\n"
                                ),
                            },
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": None,
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": "The",
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": " sum of the",
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 32,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 32}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 32,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": " first 50 prime numbers is 5117.\n",
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": types.FinishReason.STOP,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": 551,
            "candidates_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 551}
            ],
            "prompt_token_count": 31,
            "prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 31}
            ],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": 564,
            "tool_use_prompt_tokens_details": [
                {"modality": types.MediaModality.TEXT, "token_count": 564}
            ],
            "total_token_count": 1146,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
]

google_conv1_user = (
    "What is the sum of the first 50 prime numbers? "
    "Generate and run code for the calculation, and make sure you get all 50."
)

google_conv1_prompt = AIPrompt(google_conv1_user)

google_conv1_all_text = """Okay, I can calculate the sum of the first 50 prime numbers. Here's my plan:

1.  **Generate Prime Numbers:** I'll create a function to generate prime numbers. This function will start checking numbers from 2 onwards, and for each number, it will check if it's divisible by any number smaller than itself. If not, it's a prime number, and I'll add it to a list. I'll continue until I have a list of 50 prime numbers.
2.  **Calculate the Sum:** Once I have the list of the first 50 prime numbers, I'll calculate their sum.
3.  **Present the Result:** Finally, I'll display the sum.

Here's the Python code:

```python
def is_prime(n):
    if n <= 1:
     return False
    for i in range(2, int(n**0.5) + 1):
        if n % i == 0:
            return False
    return True

primes = []
num = 2
while len(primes) < 50:
    if is_prime(num):
        primes.append(num)
    num += 1

sum_of_primes = sum(primes)
print(f'{primes=}')
print(f'{sum_of_primes=}')

```
```
# Execution status: Outcome.OUTCOME_OK
primes=[2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97, 101, 103, 107, 109, 113, 127, 131, 137, 139, 149, 151, 157, 163, 167, 173, 179, 181, 191, 193, 197, 199, 211, 223, 227, 229]
sum_of_primes=5117

```
The sum of the first 50 prime numbers is 5117.
"""  # noqa: E501

google_conv1_ai_response = AIResponse(
    prompt=google_conv1_prompt,
    message_received=AssistantAIMessage(
        content=[
            AssistantAIMessageContentTextPart(
                text=(google_conv1_all_text),
                uid=None,
                type="text",
            )
        ],
        refusal=None,
        role="assistant",
    ),
    finish_reason=None,
    usage=CompletionUsage(
        model_name="gemini-2.0-flash",
        prompt_tokens=31,
        completion_tokens=551,
        total_tokens=1146,
        cached_used_tokens=None,
        cached_created_tokens=None,
        extra_fields={"tools_token_count": 564},
        usage_was_never_given=False,
        always_override_previous_usage=True,
    ),
    uid=None,
    structured_output=None,
    output_schema_was_converted_to_item_object=False,
)


@dataclass
class CoffeeShopMenuItem:
    name: str
    price: float


google_conv2_ai_prompt = AIPrompt(
    user="Generate a fake coffee shop menu",
    output_schema=list[CoffeeShopMenuItem],
)


google_conv2_raw_response_stream = [
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": "{",
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": '\n  "',
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                'item": [\n    {\n      "name": "Espresso",'
                                '\n      "price": 2.50\n    },\n    {\n     '
                                '"name": "Latte",'
                                '\n      "price": 3.75\n    },\n    {\n      '
                                '"name": "Cappuccino",'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                '\n      "price": 3.75\n    },\n  '
                                '\n    {\n      "name": "Americano",\n      '
                                '"price": 3'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                ".00\n    },\n    {\n    "
                                '  "name": "Mocha",\n      '
                                '"price": 4.25\n    },\n    {\n      '
                                '"name": "Iced Coffee",\n      '
                                '"price":'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                " 3.25\n    },\n    {\n    "
                                '  "name": "Cold Brew",\n      '
                                '"price": 4.00\n    },\n    {\n      '
                                '"name": "Hot Chocolate",\n      '
                                '"price":'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                "3.50\n    },\n    {\n     "
                                ' "name": "Chai Latte",\n      '
                                '"price": 4.00\n    },\n    {\n      '
                                '"name": "Breakfast Sandwich",\n      '
                                '"price": 6.00\n    },\n    {\n      '
                                '"name": "'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": None,
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": None,
            "candidates_tokens_details": None,
            "prompt_token_count": 7,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 7}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 7,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
    {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "video_metadata": None,
                            "thought": None,
                            "code_execution_result": None,
                            "executable_code": None,
                            "file_data": None,
                            "function_call": None,
                            "function_response": None,
                            "inline_data": None,
                            "text": (
                                'Croissant",\n     '
                                ' "price": 3.00\n    },\n    {\n      '
                                '"name": "Muffin",\n      '
                                '"price": 2.75\n    },\n    {\n      '
                                '"name": "Scone",\n      '
                                '"price": 3.25\n    },\n    {\n      '
                                '"name": "Bagel with Cream Cheese",\n      '
                                '"price": 4.00\n    }\n  ]\n}'
                            ),
                        }
                    ],
                    "role": "model",
                },
                "citation_metadata": None,
                "finish_message": None,
                "token_count": None,
                "finish_reason": "STOP",
                "avg_logprobs": None,
                "grounding_metadata": None,
                "index": None,
                "logprobs_result": None,
                "safety_ratings": None,
            }
        ],
        "create_time": None,
        "response_id": None,
        "model_version": "gemini-2.0-flash",
        "prompt_feedback": None,
        "usage_metadata": {
            "cache_tokens_details": None,
            "cached_content_token_count": None,
            "candidates_token_count": 364,
            "candidates_tokens_details": [
                {"modality": "TEXT", "token_count": 364}
            ],
            "prompt_token_count": 16,
            "prompt_tokens_details": [{"modality": "TEXT", "token_count": 16}],
            "thoughts_token_count": None,
            "tool_use_prompt_token_count": None,
            "tool_use_prompt_tokens_details": None,
            "total_token_count": 380,
        },
        "automatic_function_calling_history": None,
        "parsed": None,
    },
]

google_conv2_expected_output = [
    CoffeeShopMenuItem(name="Espresso", price=2.5),
    CoffeeShopMenuItem(name="Latte", price=3.75),
    CoffeeShopMenuItem(name="Cappuccino", price=3.75),
    CoffeeShopMenuItem(name="Americano", price=3.0),
    CoffeeShopMenuItem(name="Mocha", price=4.25),
    CoffeeShopMenuItem(name="Iced Coffee", price=3.25),
    CoffeeShopMenuItem(name="Cold Brew", price=4.0),
    CoffeeShopMenuItem(name="Hot Chocolate", price=3.5),
    CoffeeShopMenuItem(name="Chai Latte", price=4.0),
    CoffeeShopMenuItem(name="Breakfast Sandwich", price=6.0),
    CoffeeShopMenuItem(name="Croissant", price=3.0),
    CoffeeShopMenuItem(name="Muffin", price=2.75),
    CoffeeShopMenuItem(name="Scone", price=3.25),
    CoffeeShopMenuItem(name="Bagel with Cream Cheese", price=4.0),
]
