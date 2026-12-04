"""
This module contains the class to find Apache Hadoop (HDFS) configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderHadoop(ConfigFileFinderByFileName):
    """
    The class to find Apache Hadoop (HDFS) configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("core-site.xml", "core-site.xml", "xml"),
        FileSpec("hdfs-site.xml", "hdfs-site.xml", "xml")
    ] + hadoop_family_companion_specs('hadoop')

    STANDARD_LOCATIONS = [
        '/etc/hadoop/conf/core-site.xml',
        '/etc/hadoop/conf/hdfs-site.xml',
        '/opt/hadoop/etc/hadoop/core-site.xml',
        '/opt/hadoop/etc/hadoop/hdfs-site.xml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'hadoop'

ConfigFileFinder.register(ConfigFileFinderHadoop)
