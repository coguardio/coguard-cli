"""
This module contains the class to find Apache Druid configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

class ConfigFileFinderDruid(ConfigFileFinderByFileName):
    """
    The class to find Apache Druid configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec(
            r"(common\.)?runtime\.properties",
            "runtime.properties",
            "properties",
            content_regex=r"^\s*druid\."
        )
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'apache_druid'

ConfigFileFinder.register(ConfigFileFinderDruid)
