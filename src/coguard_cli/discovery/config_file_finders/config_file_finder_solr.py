"""
This module contains the class to find Apache Solr configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec
from coguard_cli.discovery.hadoop_family import hadoop_family_companion_specs

# `jaas.conf` is used by many JVM based services, so it is only attributed to Solr if
# it is located next to a `solrconfig.xml` or within a Solr directory.

class ConfigFileFinderSolr(ConfigFileFinderByFileName):
    """
    The class to find Apache Solr configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec("solrconfig.xml", "solrconfig.xml", "xml"),
        FileSpec(
            "jaas.conf",
            "jaas.conf",
            "custom",
            companion_only=True,
            path_hint="solr"
        )
    ] + hadoop_family_companion_specs('solr')

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'solr'

ConfigFileFinder.register(ConfigFileFinderSolr)
