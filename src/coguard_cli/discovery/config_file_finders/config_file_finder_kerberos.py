"""
This module contains the class to find KERBEROS configurations
inside a folder structure.
"""

import os
import shutil
import tempfile
import logging
from typing import Dict, List, Optional, Tuple
from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
import coguard_cli.discovery.config_file_finders as cff_util
from coguard_cli.print_colors import COLOR_CYAN, COLOR_TERMINATION
from coguard_cli.util import convert_string_to_posix_path

# The standard locations of the Kerberos configuration files, keyed by the default
# file name as known by the CoGuard back-end. `kdc.conf` is the configuration of the
# key distribution center, `krb5.conf` the one of the clients and libraries.
KERBEROS_STANDARD_LOCATIONS = {
    "krb5.conf": ["/etc/krb5.conf"],
    "kdc.conf": ["/etc/krb5kdc/kdc.conf", "/var/kerberos/krb5kdc/kdc.conf"]
}

class ConfigFileFinderKerberos(ConfigFileFinder):
    """
    The class to find kerberos configuration files within a file system.
    """

    def _create_temp_location_and_manifest_entry(
            self,
            path_to_file_system: str,
            location_on_current_machine: str,
            default_file_name: str = "krb5.conf") -> Optional[Tuple[Dict, str]]:
        """
        Common helper function which creates a temporary folder location for the
        configuration files, and then analyzes include directives. It returns
        a tuple containing a manifest for an kerberos service and the path to the
        temporary location.
        """
        temp_location = tempfile.mkdtemp(prefix="coguard-cli-kerberos")
        to_copy = cff_util.get_path_behind_symlinks(
            path_to_file_system,
            location_on_current_machine
        )
        if not os.path.exists(to_copy):
            logging.error("Could not resolve path to `%s`. There might be symlink.",
                          location_on_current_machine)
            return None
        # The reason we added os.sep at the end is because the file location may be
        # at the root of the path_to_file_system. In this case, if there is a separation
        # character at the end of path_to_file_system, the replace may not work.
        # That is why we just add it here.
        loc_within_machine = (os.path.dirname(location_on_current_machine)+os.sep).replace(
            path_to_file_system,
            ''
        )
        loc_within_machine = loc_within_machine[1:] \
            if loc_within_machine.startswith(os.sep) \
               else loc_within_machine
        os.makedirs(os.path.join(temp_location, loc_within_machine),
                    exist_ok=True)
        shutil.copy(
            to_copy,
            os.path.join(
                temp_location,
                loc_within_machine,
                os.path.basename(location_on_current_machine)
            )
        )
        manifest_entry = {
            "version": "1.0",
            "serviceName": "kerberos",
            "configFileList": [
                {
                    "fileName": os.path.basename(location_on_current_machine),
                    "defaultFileName": default_file_name,
                    "subPath": f"./{convert_string_to_posix_path(loc_within_machine)}",
                    "configFileType": "krb"
                }
            ],
            "complimentaryFileList": []
        }
        cff_util.extract_include_directives(
            path_to_file_system,
            location_on_current_machine,
            temp_location,
            manifest_entry,
            "krb5",
            r'include\s+"?(.*?)"?\s*;',
            r'includedir\s+"?(.*?)"?\s*;'
        )
        return (
            manifest_entry,
            temp_location
        )

    def check_for_config_files_in_standard_location(
            self, path_to_file_system: str
    ) -> Optional[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        found_entries = []
        for default_file_name, standard_locations in KERBEROS_STANDARD_LOCATIONS.items():
            for standard_location in standard_locations:
                location_on_current_machine = os.path.join(
                    path_to_file_system,
                    standard_location[1:]
                )
                if not os.path.lexists(location_on_current_machine):
                    continue
                print(
                    f"{COLOR_CYAN} Found configuration file "
                    f"{standard_location}{COLOR_TERMINATION}"
                )
                entry = self._create_temp_location_and_manifest_entry(
                    path_to_file_system,
                    location_on_current_machine,
                    default_file_name
                )
                if entry is not None:
                    found_entries.append(entry)
                break
        return self._merge_entries(found_entries)

    @staticmethod
    def _merge_entries(entries: List[Tuple[Dict, str]]) -> Optional[Tuple[Dict, str]]:
        """
        Merges multiple manifest entries for the same Kerberos installation (i.e.
        `krb5.conf` and `kdc.conf`) into one, by moving all files into the temporary
        location of the first entry.
        """
        if not entries:
            return None
        manifest_entry, temp_location = entries[0]
        for other_manifest_entry, other_temp_location in entries[1:]:
            shutil.copytree(other_temp_location, temp_location, dirs_exist_ok=True)
            shutil.rmtree(other_temp_location, ignore_errors=True)
            manifest_entry["configFileList"].extend(other_manifest_entry["configFileList"])
        return (manifest_entry, temp_location)

    def check_for_config_files_filesystem_search(
            self,
            path_to_file_system: str
    ) -> List[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        result_files = []
        for (dir_path, _, file_names) in os.walk(path_to_file_system):
            for standard_name in KERBEROS_STANDARD_LOCATIONS:
                if standard_name in file_names:
                    result_files.append(os.path.join(dir_path, standard_name))
        for result_file in result_files:
            print(
                f"{COLOR_CYAN}Found file "
                f"{result_file.replace(path_to_file_system, '')}"
                f"{COLOR_TERMINATION}"
            )
        # krb5.conf and kdc.conf residing next to each other belong together.
        entries_by_dir = {}
        for result_file in result_files:
            append_candidate = self._create_temp_location_and_manifest_entry(
                path_to_file_system,
                result_file,
                os.path.basename(result_file)
            )
            if append_candidate is None:
                continue
            entries_by_dir.setdefault(os.path.dirname(result_file), []).append(
                append_candidate
            )
        return [self._merge_entries(entries) for entries in entries_by_dir.values()]

    def check_call_command_in_container(
            self,
            path_to_file_system: str,
            docker_config: Dict
    ) -> List[Tuple[Dict, str]]:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        result_files = cff_util.common_call_command_in_container(
            docker_config,
            r"kadmin.*\s+([^\s]+)"
        )
        results = []
        for result_file in result_files:
            print(
                f"{COLOR_CYAN}Found file "
                f"{result_file.replace(path_to_file_system, '')}"
                f"{COLOR_TERMINATION}"
            )
            append_candidate = self._create_temp_location_and_manifest_entry(
                path_to_file_system,
                os.path.join(path_to_file_system, result_file)
            )
            if append_candidate is None:
                continue
            results.append(append_candidate)
        return results

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'kerberos'

ConfigFileFinder.register(ConfigFileFinderKerberos)
