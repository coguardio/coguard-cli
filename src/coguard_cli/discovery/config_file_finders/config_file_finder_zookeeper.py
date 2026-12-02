"""
This module contains the class to find Apache ZooKeeper configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

class ConfigFileFinderZookeeper(ConfigFileFinderByFileName):
    """
    The class to find Apache ZooKeeper configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("zoo.cfg", "zoo.cfg", "properties")
    ]

    STANDARD_LOCATIONS = [
        '/conf/zoo.cfg',
        '/etc/zookeeper/conf/zoo.cfg',
        '/opt/zookeeper/conf/zoo.cfg',
        '/apache-zookeeper/conf/zoo.cfg'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'zookeeper'

ConfigFileFinder.register(ConfigFileFinderZookeeper)
