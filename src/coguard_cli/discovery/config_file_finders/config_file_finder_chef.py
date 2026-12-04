"""
This module contains the class to find Chef Infra Server configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

class ConfigFileFinderChef(ConfigFileFinderByFileName):
    """
    The class to find Chef Infra Server configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("chef-server.rb", "chef-server.rb", "custom")
    ]

    STANDARD_LOCATIONS = [
        '/etc/opscode/chef-server.rb'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'chef'

ConfigFileFinder.register(ConfigFileFinderChef)
