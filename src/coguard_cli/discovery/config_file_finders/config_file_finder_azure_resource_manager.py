"""
This module contains the class to find Azure Resource Manager (ARM) template configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec

# Every ARM template declares its schema, and only deployment templates (as opposed
# to e.g. parameter files) use one of the `*deploymentTemplate.json` schemas.
ARM_TEMPLATE_SCHEMA_REGEX = r'"\$schema"\s*:\s*"[^"]*deploymentTemplate\.json'

class ConfigFileFinderAzureResourceManager(ConfigFileFinderByFileName):
    """
    The class to find Azure Resource Manager (ARM) templates within a file system.
    """

    FILE_SPECS = [
        FileSpec(
            r".*\.json",
            "template.json",
            "json",
            content_regex=ARM_TEMPLATE_SCHEMA_REGEX
        )
    ]

    IS_CLUSTER_SERVICE = True

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'azureresourcemanager'

ConfigFileFinder.register(ConfigFileFinderAzureResourceManager)
