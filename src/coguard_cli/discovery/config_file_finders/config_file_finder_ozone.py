"""
This module contains the class to find Apache Ozone configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderOzone(ConfigFileFinderByFileName):
    """
    The class to find Apache Ozone configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("ozone-site.xml", "ozone-site.xml", "xml")
    ] + hadoop_family_companion_specs('ozone')

    STANDARD_LOCATIONS = [
        '/etc/hadoop/ozone-site.xml',
        '/opt/hadoop/etc/hadoop/ozone-site.xml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'ozone'

ConfigFileFinder.register(ConfigFileFinderOzone)
