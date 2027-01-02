"""
This module contains a factory to produce the config file finder
instances needed to check a given container.
"""

import inspect
from typing import Generator, Type

#pylint: disable=unused-import
from coguard_cli.discovery.config_file_finders.config_file_finder_nginx \
    import ConfigFileFinderNginx
from coguard_cli.discovery.config_file_finders.config_file_finder_mysql \
    import ConfigFileFinderMysql
from coguard_cli.discovery.config_file_finders.config_file_finder_kafka \
    import ConfigFileFinderKafka
from coguard_cli.discovery.config_file_finders.config_file_finder_mongodb \
    import ConfigFileFinderMongodb
from coguard_cli.discovery.config_file_finders.config_file_finder_apache \
    import ConfigFileFinderApache
from coguard_cli.discovery.config_file_finders.config_file_finder_kerberos \
    import ConfigFileFinderKerberos
from coguard_cli.discovery.config_file_finders.config_file_finder_postgres \
    import ConfigFileFinderPostgres
from coguard_cli.discovery.config_file_finders.config_file_finder_elasticsearch \
    import ConfigFileFinderElasticsearch
from coguard_cli.discovery.config_file_finders.config_file_finder_tomcat \
    import ConfigFileFinderTomcat
from coguard_cli.discovery.config_file_finders.config_file_finder_open_telemetry_collector \
    import ConfigFileFinderOpenTelemetryCollector
from coguard_cli.discovery.config_file_finders.config_file_finder_redis \
    import ConfigFileFinderRedis
from coguard_cli.discovery.config_file_finders.config_file_finder_netlify \
    import ConfigFileFinderNetlify
from coguard_cli.discovery.config_file_finders.config_file_finder_dockerfile \
    import ConfigFileFinderDockerfile
from coguard_cli.discovery.config_file_finders.config_file_finder_docker_compose \
    import ConfigFileFinderDockerCompose
from coguard_cli.discovery.config_file_finders.config_file_finder_kubernetes \
    import ConfigFileFinderKubernetes
from coguard_cli.discovery.config_file_finders.config_file_finder_helm \
    import ConfigFileFinderHelm
from coguard_cli.discovery.config_file_finders.config_file_finder_terraform \
    import ConfigFileFinderTerraform
from coguard_cli.discovery.config_file_finders.config_file_finder_aws_cfn \
    import ConfigFileFinderCloudformation
from coguard_cli.discovery.config_file_finders.config_file_finder_iis \
    import ConfigFileFinderIis
from coguard_cli.discovery.config_file_finders.config_file_finder_rabbitmq \
    import ConfigFileFinderRabbitmq
from coguard_cli.discovery.config_file_finders.config_file_finder_ansible \
    import ConfigFileFinderAnsible
from coguard_cli.discovery.config_file_finders.config_file_finder_github_actions \
    import ConfigFileFinderGitHubActions
from coguard_cli.discovery.config_file_finders.config_file_finder_systemd \
    import ConfigFileFinderSystemd
from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finders.config_file_finder_grafana \
    import ConfigFileFinderGrafana
from coguard_cli.discovery.config_file_finders.config_file_finder_openapi \
    import ConfigFileFinderOpenApi
from coguard_cli.discovery.config_file_finders.config_file_finder_docker_daemon \
    import ConfigFileFinderDockerDaemon
from coguard_cli.discovery.config_file_finders.config_file_finder_rethinkdb \
    import ConfigFileFinderRethinkdb
from coguard_cli.discovery.config_file_finders.config_file_finder_cassandra \
    import ConfigFileFinderCassandra
from coguard_cli.discovery.config_file_finders.config_file_finder_open_afs \
    import ConfigFileFinderOpenAfs
from coguard_cli.discovery.config_file_finders.config_file_finder_pulumi \
    import ConfigFileFinderPulumi
from coguard_cli.discovery.config_file_finders.config_file_finder_hadoop \
    import ConfigFileFinderHadoop
from coguard_cli.discovery.config_file_finders.config_file_finder_chef \
    import ConfigFileFinderChef
from coguard_cli.discovery.config_file_finders.config_file_finder_azure_resource_manager \
    import ConfigFileFinderAzureResourceManager
from coguard_cli.discovery.config_file_finders.config_file_finder_openvpn \
    import ConfigFileFinderOpenvpn
from coguard_cli.discovery.config_file_finders.config_file_finder_spark \
    import ConfigFileFinderSpark
from coguard_cli.discovery.config_file_finders.config_file_finder_druid \
    import ConfigFileFinderDruid
from coguard_cli.discovery.config_file_finders.config_file_finder_jenkins \
    import ConfigFileFinderJenkins
from coguard_cli.discovery.config_file_finders.config_file_finder_ozone \
    import ConfigFileFinderOzone
from coguard_cli.discovery.config_file_finders.config_file_finder_hive \
    import ConfigFileFinderHive
from coguard_cli.discovery.config_file_finders.config_file_finder_yarn \
    import ConfigFileFinderYarn
from coguard_cli.discovery.config_file_finders.config_file_finder_hbase \
    import ConfigFileFinderHbase
from coguard_cli.discovery.config_file_finders.config_file_finder_zookeeper \
    import ConfigFileFinderZookeeper
from coguard_cli.discovery.config_file_finders.config_file_finder_knox \
    import ConfigFileFinderKnox
from coguard_cli.discovery.config_file_finders.config_file_finder_ranger \
    import ConfigFileFinderRanger
from coguard_cli.discovery.config_file_finders.config_file_finder_atlas \
    import ConfigFileFinderAtlas
from coguard_cli.discovery.config_file_finders.config_file_finder_solr \
    import ConfigFileFinderSolr
from coguard_cli.discovery.config_file_finders.config_file_finder_nifi \
    import ConfigFileFinderNifi
from coguard_cli.discovery.config_file_finders.config_file_finder_hostapd \
    import ConfigFileFinderHostapd
from coguard_cli.discovery.config_file_finders.config_file_finder_prime_rl \
    import ConfigFileFinderPrimeRl

def _all_subclasses(cls: Type) -> Generator[Type, None, None]:
    """
    Recursively yields all subclasses of `cls`. Finders may inherit from
    intermediate base classes like `ConfigFileFinderByFileName`.
    """
    for subclass in cls.__subclasses__():
        yield subclass
        yield from _all_subclasses(subclass)

def config_file_finder_factory() -> Generator[ConfigFileFinder, None, None]:
    """
    The factory to get different instances to find configuration files.

    :returns: A generator continuously yielding subclasses of :class:`ConfigFileFinder`.
    """
    for cls in _all_subclasses(ConfigFileFinder):
        if not inspect.isabstract(cls):
            yield cls()
