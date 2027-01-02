"""
This module contains the class to find prime-rl (https://github.com/PrimeIntellect-ai/prime-rl)
configuration files inside a folder structure.
"""

import logging
import os
import re
from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec, CONTENT_CHECK_READ_LIMIT

# prime-rl entrypoint configurations may declare which entrypoint they belong to.
MODE_REGEX = r'^mode\s*=\s*["\'](rl|sft|eval)["\']'

# Content which identifies a TOML file as a prime-rl configuration: an explicit `mode`,
# the launch command in the header comment (a convention of the prime-rl repository),
# sections that only prime-rl uses (including the data sources of `sft`), or the dotted
# environment keys of the `verifiers` library that prime-rl's sources are configured with.
PRIME_RL_CONTENT_REGEX = (
    MODE_REGEX +
    r'|^\s*#.*\buv run (rl|sft|inference|eval)\s+@'
    r'|^\s*\[\[?(orchestrator|trainer|inference|vllm|weight_broadcast|rollout_transport)[.\]]'
    r'|^\s*\[\[?data\.(source|fake)[.\]]'
    r'|^\s*env\.(taskset|agent)\.'
)

# The default file names of the CoGuard back-end by entrypoint.
DEFAULT_FILE_NAME_BY_ENTRYPOINT = {
    "rl": "rl.toml",
    "sft": "sft.toml",
    "infer": "infer.toml",
    "inference": "infer.toml",
    "eval": "eval.toml",
}

def _mode_of_file(file_path: str):
    """
    Returns the entrypoint given by the `mode` field of the file, or None.
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file_stream:
            content = file_stream.read(CONTENT_CHECK_READ_LIMIT)
    except OSError:
        logging.debug("Could not read %s to determine the prime-rl mode.", file_path)
        return None
    match = re.search(MODE_REGEX, content, re.MULTILINE)
    return match.group(1) if match else None

def _default_file_name(file_path: str) -> str:
    """
    Determines the default file name as known by the back-end: the entrypoint given
    by `mode`, and otherwise the entrypoint the file is named after.
    """
    mode = _mode_of_file(file_path)
    if mode is not None:
        return DEFAULT_FILE_NAME_BY_ENTRYPOINT[mode]
    prefix = re.match(r'(rl|sft|infer|inference|eval)', os.path.basename(file_path))
    return DEFAULT_FILE_NAME_BY_ENTRYPOINT[prefix.group(1)] if prefix else "rl.toml"

class ConfigFileFinderPrimeRl(ConfigFileFinderByFileName):
    """
    The class to find prime-rl configuration files within a file system.

    prime-rl configurations are TOML files passed to its entrypoints
    (`uv run rl @ rl.toml`, `sft`, `inference`, `eval`). They are found if

    - they are named after the entrypoint, e.g. `rl.toml`, `sft_lora.toml`,
      `infer.toml` or `eval-math.toml`, and look like a prime-rl configuration, or
    - they declare their entrypoint with a top-level `mode = "rl"|"sft"|"eval"`.

    Overlays (e.g. the hardware specific `gpu/rl/h200.toml` of the recipes), which only
    make sense when merged onto a base configuration, are not picked up, since the
    back-end evaluates every file on its own.
    """

    FILE_SPECS = [
        FileSpec(
            r"(rl|sft|infer|inference|eval)([-_.][^/]*)?\.toml",
            _default_file_name,
            "toml",
            content_regex=PRIME_RL_CONTENT_REGEX
        ),
        FileSpec(
            r"(?!pyproject\.toml$).+\.toml",
            _default_file_name,
            "toml",
            content_regex=MODE_REGEX
        )
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'prime_rl'

ConfigFileFinder.register(ConfigFileFinderPrimeRl)
