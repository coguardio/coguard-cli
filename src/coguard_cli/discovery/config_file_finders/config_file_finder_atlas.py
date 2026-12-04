"""
This module contains the class to find Apache Atlas configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderAtlas(ConfigFileFinderByFileName):
    """
    The class to find Apache Atlas configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("atlas-application.properties", "atlas-application.properties", "properties")
    ] + hadoop_family_companion_specs('atlas')

    STANDARD_LOCATIONS = [
        '/opt/atlas/conf/atlas-application.properties',
        '/etc/atlas/conf/atlas-application.properties'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'atlas'

ConfigFileFinder.register(ConfigFileFinderAtlas)
