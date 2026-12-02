"""
This module contains helpers shared by the configuration file finders of the
Hadoop ecosystem (Hadoop, YARN, Ozone, HBase, Hive, Knox, Atlas, Solr, Ranger).

Besides their main configuration files, these services carry configuration files
which the CoGuard back-end checks as well, but which are not specific to a single
service: the SSL settings (`ssl-client.xml`, `ssl-server.xml`), the service level
authorization (`hadoop-policy.xml`), the Kafka client configuration
(`kafka-client.conf`) and the configuration of the Ranger plugin
(`ranger-<plugin>-security.xml`, `ranger-<plugin>-audit.xml`, ...).

These files are picked up if they reside next to a main configuration file of the
service. Since several services often share one configuration directory (e.g.
HDFS and YARN in `/etc/hadoop/conf`), the files which are not specific to a
service are attributed to the service coming first in `HADOOP_FAMILY_PRIORITY`,
so that the same file is not reported twice.
"""

import os
from typing import List
from coguard_cli.discovery.config_file_finder_by_file_name import FileSpec

HADOOP_FAMILY_PRIORITY = [
    "hadoop", "yarn", "ozone", "hbase", "hive", "knox", "atlas", "solr", "ranger"
]

# Regular expressions for the main configuration files of each service.
HADOOP_FAMILY_PRIMARY_FILES = {
    "hadoop": r"(core|hdfs)-site\.xml",
    "yarn": r"(yarn|mapred)-site\.xml",
    "ozone": r"ozone-site\.xml",
    "hbase": r"hbase-site\.xml",
    "hive": r"hive-site\.xml",
    "knox": r"gateway-site\.xml",
    "atlas": r"atlas-application\.properties",
    "solr": r"solrconfig\.xml",
    "ranger": r"ranger-(admin|ugsync)-site\.xml",
}

# The name of the Ranger plugin of each service, as used in the file names of the
# plugin configuration (e.g. `ranger-hdfs-security.xml`).
RANGER_PLUGIN_NAMES = {
    "hadoop": "hdfs",
    "yarn": "yarn",
    "ozone": "ozone",
    "hbase": "hbase",
    "hive": "hive",
    "knox": "knox",
    "atlas": "atlas",
    "solr": "solr",
}

def hadoop_family_companion_specs(service_name: str) -> List[FileSpec]:
    """
    Returns the file specifications of the companion configuration files for the
    service `service_name`, which needs to be part of `HADOOP_FAMILY_PRIORITY`.
    """
    higher_priority_services = HADOOP_FAMILY_PRIORITY[
        :HADOOP_FAMILY_PRIORITY.index(service_name)
    ]
    unless_sibling_regex = "|".join(
        f"(?:{HADOOP_FAMILY_PRIMARY_FILES[service]})"
        for service in higher_priority_services
    ) or None
    specs = [
        FileSpec(
            r"ssl-(client|server)\.xml",
            os.path.basename,
            "xml",
            companion_only=True,
            unless_sibling_regex=unless_sibling_regex
        )
    ]
    if service_name in ("hadoop", "yarn", "ozone"):
        specs.append(FileSpec(
            r"hadoop-policy\.xml",
            os.path.basename,
            "xml",
            companion_only=True,
            unless_sibling_regex=unless_sibling_regex
        ))
    if service_name in RANGER_PLUGIN_NAMES:
        specs.append(FileSpec(
            r"kafka-client\.conf",
            os.path.basename,
            "custom",
            companion_only=True,
            unless_sibling_regex=unless_sibling_regex
        ))
        specs.append(FileSpec(
            rf"ranger-{RANGER_PLUGIN_NAMES[service_name]}-[a-z-]+\.xml",
            os.path.basename,
            "xml",
            companion_only=True
        ))
    return specs
