"""
This module contains the class to find Apache Hadoop YARN configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

class ConfigFileFinderYarn(ConfigFileFinderByFileName):
    """
    The class to find Apache Hadoop YARN configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("yarn-site.xml", "yarn-site.xml", "xml"),
        FileSpec("mapred-site.xml", "mapred-site.xml", "xml"),
        FileSpec("container-executor.cfg", "container-executor.cfg", "properties")
    ] + hadoop_family_companion_specs('yarn')

    STANDARD_LOCATIONS = [
        '/etc/hadoop/conf/yarn-site.xml',
        '/etc/hadoop/conf/mapred-site.xml',
        '/etc/hadoop/conf/container-executor.cfg',
        '/opt/hadoop/etc/hadoop/yarn-site.xml',
        '/opt/hadoop/etc/hadoop/mapred-site.xml',
        '/opt/hadoop/etc/hadoop/container-executor.cfg'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'yarn'

ConfigFileFinder.register(ConfigFileFinderYarn)
