"""
This module contains the class to find Jenkins configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

# The main Jenkins configuration `config.xml` has the root element `hudson`; job
# configurations, which share the file name, do not. Configuration-as-code files
# (`jenkins.yaml`) are recognized by their top-level `jenkins` key.

class ConfigFileFinderJenkins(ConfigFileFinderByFileName):
    """
    The class to find Jenkins configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec(
            "config.xml",
            "config.xml",
            "xml",
            content_regex=r"<hudson[\s>]"
        ),
        FileSpec(
            r".*\.ya?ml",
            "config.yml",
            "yaml",
            content_regex=r"^jenkins:\s*$"
        )
    ]

    STANDARD_LOCATIONS = [
        '/var/jenkins_home/config.xml',
        '/var/lib/jenkins/config.xml',
        '/var/jenkins_home/jenkins.yaml',
        '/var/lib/jenkins/jenkins.yaml'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'jenkins'

ConfigFileFinder.register(ConfigFileFinderJenkins)
