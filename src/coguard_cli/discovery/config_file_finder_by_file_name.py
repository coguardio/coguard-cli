"""
This module contains a reusable base class for services whose configuration
files can be recognized by their file name alone (optionally confirmed by a cheap
look at the file contents). Most services supported by the CoGuard back-end fall
into this category, e.g. the Hadoop ecosystem (`core-site.xml`, `hive-site.xml`,
...), ZooKeeper (`zoo.cfg`) or Apache Spark (`spark-defaults.conf`).

Instead of re-implementing the three search strategies of :class:`ConfigFileFinder`
for every such service, a child class only declares

- the CoGuard service name (by implementing `get_service_name`),
- a list of :class:`FileSpec` describing the files belonging to the service,
- optionally a list of standard locations.
"""

import logging
import os
import re
from abc import ABC
from typing import Callable, Dict, List, NamedTuple, Optional, Tuple, Union
from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
import coguard_cli.discovery.config_file_finders as cff_util
from coguard_cli.print_colors import COLOR_CYAN, COLOR_TERMINATION

# The amount of bytes read from a file when its contents are being checked to
# confirm that it belongs to a service. Configuration files with generic names
# usually identify themselves within the first few lines.
CONTENT_CHECK_READ_LIMIT = 64 * 1024

class FileSpec(NamedTuple):
    """
    The description of one configuration file belonging to a service.

    :param file_name_regex: A regular expression which needs to match the full base
                            name of the file.
    :param default_file_name: The default file name as known by the CoGuard back-end
                              (see `supported_services.json` in the back-end). It can
                              also be a function taking the path of the found file and
                              returning the default file name.
    :param config_file_type: The configuration file type as known by the CoGuard back-end.
    :param content_regex: If set, the file is only considered if this regular
                          expression is found within the first
                          `CONTENT_CHECK_READ_LIMIT` bytes of the file. This is used to
                          rule out false positives for generic file names.
    :param companion_only: If set, the file is only considered if a file of the same
                           service which is not a companion file resides in the same
                           directory, or if `path_hint` is part of the directory path.
                           This is used for generic file names like `jaas.conf`, which
                           are used by many different services.
    :param path_hint: See `companion_only`. Compared case-insensitively.
    :param unless_sibling_regex: If set, the file is not considered if a file whose name
                                 fully matches this regular expression resides in the
                                 same directory. This is used to attribute files that are
                                 shared between services (e.g. `ssl-client.xml` in a
                                 Hadoop configuration directory) to only one of them.
    """
    file_name_regex: str
    default_file_name: Union[str, Callable[[str], str]]
    config_file_type: str
    content_regex: Optional[str] = None
    companion_only: bool = False
    path_hint: Optional[str] = None
    unless_sibling_regex: Optional[str] = None

def file_content_matches(file_path: str, content_regex: str) -> bool:
    """
    Helper function to determine if the regular expression `content_regex` is found
    at the beginning of the file at `file_path`. The search is multi-line and case
    insensitive.
    """
    try:
        with open(file_path, 'r', encoding='utf-8', errors='ignore') as file_stream:
            content = file_stream.read(CONTENT_CHECK_READ_LIMIT)
    except OSError:
        logging.debug("Could not read %s for content checking.", file_path)
        return False
    return re.search(content_regex, content, re.MULTILINE | re.IGNORECASE) is not None

class ConfigFileFinderByFileName(ConfigFileFinder, ABC):
    """
    Base class for configuration file finders which identify configuration files by
    their name. Child classes need to implement `get_service_name` and set the class
    attribute `FILE_SPECS`, and may set `STANDARD_LOCATIONS` and `IS_CLUSTER_SERVICE`.
    """

    FILE_SPECS: List[FileSpec] = []
    # Absolute paths (as seen inside the scanned file system) where the configuration
    # files are commonly located.
    STANDARD_LOCATIONS: List[str] = []
    IS_CLUSTER_SERVICE: bool = False

    def _matching_spec(self, file_path: str, resolved_path: str) -> Optional[FileSpec]:
        """
        Returns the first file specification matching the file at `file_path`, or None.
        `resolved_path` is the location of the file with symlinks resolved within the
        scanned file system, which is used to check the contents.
        """
        file_name = os.path.basename(file_path)
        for spec in self.FILE_SPECS:
            if not re.fullmatch(spec.file_name_regex, file_name):
                continue
            if spec.content_regex is not None and \
               not file_content_matches(resolved_path, spec.content_regex):
                continue
            return spec
        return None

    @staticmethod
    def _file_tuple(file_path: str, spec: FileSpec) -> Tuple[str, str, str, str]:
        """
        Creates the tuple as expected by
        `create_temp_location_and_manifest_entry_same_service`.
        """
        default_file_name = spec.default_file_name \
            if isinstance(spec.default_file_name, str) \
               else spec.default_file_name(file_path)
        return (
            os.path.basename(file_path),
            file_path,
            default_file_name,
            spec.config_file_type
        )

    def _filter_matches(
            self,
            path_to_file_system: str,
            file_paths: List[str]) -> List[Tuple[str, FileSpec]]:
        """
        Matches the given file paths against the file specifications and removes
        companion files which do not reside next to a primary file of the service.
        """
        def relative_dir(file_path: str) -> str:
            return os.path.relpath(os.path.dirname(file_path), path_to_file_system)

        matches = []
        for file_path in file_paths:
            # Symlinks are resolved within the scanned file system, so that e.g. an
            # absolute symlink inside a container image does not point to the host.
            resolved_path = cff_util.get_path_behind_symlinks(path_to_file_system, file_path)
            if resolved_path is None or not os.path.isfile(resolved_path):
                logging.debug("Could not resolve %s to a file. Ignoring.", file_path)
                continue
            spec = self._matching_spec(file_path, resolved_path)
            if spec is not None:
                matches.append((file_path, spec))
        primary_dirs = {
            os.path.dirname(file_path) for file_path, spec in matches
            if not spec.companion_only
        }
        def has_excluding_sibling(file_path: str, spec: FileSpec) -> bool:
            if spec.unless_sibling_regex is None:
                return False
            try:
                siblings = os.listdir(os.path.dirname(file_path))
            except OSError:
                return False
            return any(re.fullmatch(spec.unless_sibling_regex, sibling)
                       for sibling in siblings)
        return [
            (file_path, spec) for file_path, spec in matches
            if (not spec.companion_only
                or os.path.dirname(file_path) in primary_dirs
                or (spec.path_hint is not None and
                    spec.path_hint.lower() in relative_dir(file_path).lower()))
            and not has_excluding_sibling(file_path, spec)
        ]

    def _create_manifest_entries(
            self,
            path_to_file_system: str,
            matches: List[Tuple[str, FileSpec]]) -> List[Tuple[Dict, str]]:
        """
        Groups the matched files by their sub path, and creates one manifest entry
        with a temporary folder containing the configuration files per group.
        """
        if not matches:
            return []
        spec_by_path = dict(matches)
        grouped_files = cff_util.group_found_files_by_subpath(
            path_to_file_system,
            list(spec_by_path.keys())
        )
        results = []
        for group in grouped_files.values():
            entry = cff_util.create_temp_location_and_manifest_entry_same_service(
                path_to_file_system,
                [self._file_tuple(file_path, spec_by_path[file_path]) for file_path in group],
                self.get_service_name()
            )
            if entry is not None:
                results.append(entry)
        return results

    @staticmethod
    def _print_found_files(path_to_file_system: str, file_paths: List[str]):
        """
        Prints the found configuration files to the terminal.
        """
        for file_path in file_paths:
            print(
                f"{COLOR_CYAN}Found file "
                f"{file_path.replace(path_to_file_system, '')}"
                f"{COLOR_TERMINATION}"
            )

    def check_for_config_files_in_standard_location(
            self, path_to_file_system: str
    ) -> Optional[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        locations_on_current_machine = [
            os.path.join(path_to_file_system, entry.lstrip('/'))
            for entry in self.STANDARD_LOCATIONS
        ]
        existing_locations = [
            location for location in locations_on_current_machine
            if os.path.lexists(location)
        ]
        # Files next to the ones in the standard locations, e.g. companion files,
        # belong to the same installation.
        sibling_locations = []
        for directory in sorted({os.path.dirname(location) for location in existing_locations}):
            try:
                sibling_locations.extend(
                    os.path.join(directory, file_name)
                    for file_name in sorted(os.listdir(directory))
                )
            except OSError:
                logging.debug("Could not list the directory %s", directory)
        candidates = list(dict.fromkeys(existing_locations + sibling_locations))
        matches = self._filter_matches(path_to_file_system, candidates)
        if not matches:
            logging.debug("Could not find %s files in the standard locations.",
                          self.get_service_name())
            return None
        self._print_found_files(path_to_file_system, [entry[0] for entry in matches])
        return cff_util.create_temp_location_and_manifest_entry_same_service(
            path_to_file_system,
            [self._file_tuple(file_path, spec) for file_path, spec in matches],
            self.get_service_name()
        )

    def check_for_config_files_filesystem_search(
            self,
            path_to_file_system: str
    ) -> List[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        name_regexes = [re.compile(spec.file_name_regex) for spec in self.FILE_SPECS]
        candidates = []
        logging.debug("Trying to find %s files by searching"
                      " for the standard names in the filesystem.",
                      self.get_service_name())
        for (dir_path, _, file_names) in os.walk(path_to_file_system):
            candidates.extend(
                os.path.join(dir_path, file_name)
                for file_name in file_names
                if any(name_regex.fullmatch(file_name) for name_regex in name_regexes)
            )
        matches = self._filter_matches(path_to_file_system, candidates)
        self._print_found_files(path_to_file_system, [entry[0] for entry in matches])
        return self._create_manifest_entries(path_to_file_system, matches)

    def check_call_command_in_container(
            self,
            path_to_file_system: str,
            docker_config: Dict
    ) -> List[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference. The services covered
        by this class are found by their file names, hence there is no call command
        analysis.
        """
        return []

    def is_cluster_service(self):
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return self.IS_CLUSTER_SERVICE
