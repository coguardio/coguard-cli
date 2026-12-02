"""
This module contains the class to find Apache Hive configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderHive(ConfigFileFinderByFileName):
    """
    The class to find Apache Hive configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("hive-site.xml", "hive-site.xml", "xml")
    ] + hadoop_family_companion_specs('hive')

    STANDARD_LOCATIONS = [
        '/opt/hive/conf/hive-site.xml',
        '/etc/hive/conf/hive-site.xml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'hive'

ConfigFileFinder.register(ConfigFileFinderHive)
