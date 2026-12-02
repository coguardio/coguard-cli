"""
This module contains the class to find Apache NiFi configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

# `bootstrap.conf` is a generic name, so it is only attributed to NiFi if it is
# located next to a `nifi.properties` or within a NiFi directory.

class ConfigFileFinderNifi(ConfigFileFinderByFileName):
    """
    The class to find Apache NiFi configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("nifi.properties", "nifi.properties", "properties"),
        FileSpec(
            "bootstrap.conf",
            "bootstrap.conf",
            "properties",
            companion_only=True,
            path_hint="nifi"
        )
    ]

    STANDARD_LOCATIONS = [
        '/opt/nifi/nifi-current/conf/nifi.properties',
        '/opt/nifi/nifi-current/conf/bootstrap.conf'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'apache_nifi'

ConfigFileFinder.register(ConfigFileFinderNifi)
