"""
This module contains the class to find Apache Spark configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

class ConfigFileFinderSpark(ConfigFileFinderByFileName):
    """
    The class to find Apache Spark configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("spark-defaults.conf", "spark-defaults.conf", "properties")
    ]

    STANDARD_LOCATIONS = [
        '/opt/spark/conf/spark-defaults.conf',
        '/etc/spark/conf/spark-defaults.conf'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'apache_spark'

ConfigFileFinder.register(ConfigFileFinderSpark)
