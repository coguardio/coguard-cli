"""
This module contains the class to find Apache Knox configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderKnox(ConfigFileFinderByFileName):
    """
    The class to find Apache Knox configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("gateway-site.xml", "gateway-site.xml", "xml")
    ] + hadoop_family_companion_specs('knox')

    STANDARD_LOCATIONS = [
        '/opt/knox/conf/gateway-site.xml',
        '/etc/knox/conf/gateway-site.xml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'knox'

ConfigFileFinder.register(ConfigFileFinderKnox)
