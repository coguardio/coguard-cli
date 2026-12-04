"""
This module contains the class to find Apache HBase configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderHbase(ConfigFileFinderByFileName):
    """
    The class to find Apache HBase configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("hbase-site.xml", "hbase-site.xml", "xml")
    ] + hadoop_family_companion_specs('hbase')

    STANDARD_LOCATIONS = [
        '/etc/hbase/conf/hbase-site.xml',
        '/opt/hbase/conf/hbase-site.xml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'hbase'

ConfigFileFinder.register(ConfigFileFinderHbase)
