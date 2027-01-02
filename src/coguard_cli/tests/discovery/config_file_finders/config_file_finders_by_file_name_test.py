"""
Tests for the configuration file finders based on ConfigFileFinderByFileName. The
detection of the mandatory files of each service is covered by
`back_end_parity_test.py`; these tests cover the measures against false positives
and the attribution of files shared between services.
"""

import json
import os
import shutil
import tempfile
import unittest
from coguard_cli.discovery.config_file_finders.config_file_finder_atlas \
    import ConfigFileFinderAtlas
from coguard_cli.discovery.config_file_finders.config_file_finder_azure_resource_manager \
    import ConfigFileFinderAzureResourceManager
from coguard_cli.discovery.config_file_finders.config_file_finder_druid \
    import ConfigFileFinderDruid
from coguard_cli.discovery.config_file_finders.config_file_finder_hadoop \
    import ConfigFileFinderHadoop
from coguard_cli.discovery.config_file_finders.config_file_finder_hostapd \
    import ConfigFileFinderHostapd
from coguard_cli.discovery.config_file_finders.config_file_finder_hive \
    import ConfigFileFinderHive
from coguard_cli.discovery.config_file_finders.config_file_finder_prime_rl \
    import ConfigFileFinderPrimeRl
from coguard_cli.discovery.config_file_finders.config_file_finder_jenkins \
    import ConfigFileFinderJenkins
from coguard_cli.discovery.config_file_finders.config_file_finder_nifi \
    import ConfigFileFinderNifi
from coguard_cli.discovery.config_file_finders.config_file_finder_openvpn \
    import ConfigFileFinderOpenvpn
from coguard_cli.discovery.config_file_finders.config_file_finder_ranger \
    import ConfigFileFinderRanger
from coguard_cli.discovery.config_file_finders.config_file_finder_solr \
    import ConfigFileFinderSolr
from coguard_cli.discovery.config_file_finders.config_file_finder_yarn \
    import ConfigFileFinderYarn

class TestConfigFileFindersByFileName(unittest.TestCase):
    """
    The class for testing the finders based on ConfigFileFinderByFileName.
    """

    def setUp(self):
        self.file_system = tempfile.mkdtemp()
        self.temp_locations = []

    def tearDown(self):
        shutil.rmtree(self.file_system, ignore_errors=True)
        for temp_location in self.temp_locations:
            shutil.rmtree(temp_location, ignore_errors=True)

    def _write(self, relative_path, content="# placeholder\n"):
        path = os.path.join(self.file_system, relative_path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)

    def _found(self, finder):
        """
        Runs the full search of `finder`, and returns the set of tuples of the file
        path relative to the scanned folder and the default file name.
        """
        results = finder.find_configuration_files(self.file_system, {})
        self.temp_locations.extend(temp_location for _, temp_location in results)
        for manifest, _ in results:
            self.assertEqual(manifest["serviceName"], finder.get_service_name())
        return {
            (os.path.join(entry["subPath"][2:], entry["fileName"]), entry["defaultFileName"])
            for manifest, _ in results
            for entry in manifest["configFileList"]
        }

    def test_openvpn(self):
        """
        OpenVPN configurations are recognized by their device, and classified as
        server or client configurations.
        """
        self._write("vpn/server.conf", "port 1194\ndev tun\n")
        self._write("vpn/office.ovpn", "dev tap\nremote vpn.example.com\n")
        self._write("vpn/roadwarrior.conf", "client\ndev tun\n")
        self._write("web/server.conf", "listen 80\n")
        self.assertSetEqual(self._found(ConfigFileFinderOpenvpn()), {
            ("vpn/server.conf", "server.conf"),
            ("vpn/office.ovpn", "client.conf"),
            ("vpn/roadwarrior.conf", "client.conf"),
        })

    def test_hostapd(self):
        """
        hostapd configurations are found by their default name, the `hostapd-<suffix>`
        scheme of OpenWrt and per-interface files in a hostapd folder. Other `.conf`
        files are ignored, in particular wpa_supplicant configurations. (None of the
        files is in a standard location, so that the file system search is used.)
        """
        conf = "interface=wlan0\nhw_mode=g\nchannel=6\nssid=test\n"
        self._write("ap/hostapd/hostapd.conf", conf)
        self._write("ap/hostapd/notes.conf", "some = thing\n")
        self._write("ap/hostapd/wpa_supplicant.conf", "ctrl_interface=/run\ninterface=x\n")
        self._write("deb/etc/hostapd/wlan1.conf", "interface=wlan1\nhw_mode=a\n")
        self._write("openwrt/var/run/hostapd-phy0.conf", conf)
        self._write("srv/app/wlan0.conf", conf)
        self.assertSetEqual(self._found(ConfigFileFinderHostapd()), {
            ("ap/hostapd/hostapd.conf", "hostapd.conf"),
            ("deb/etc/hostapd/wlan1.conf", "hostapd.conf"),
            ("openwrt/var/run/hostapd-phy0.conf", "hostapd.conf"),
        })

    def test_hostapd_standard_location(self):
        """
        `/etc/hostapd.conf` is found, but other configuration files in `/etc` are not
        attributed to hostapd, even if they look similar.
        """
        self._write("etc/hostapd.conf", "interface=wlan0\nhw_mode=g\n")
        self._write("etc/wpa_supplicant.conf", "ctrl_interface=/run\nnetwork={\n}\n")
        self._write("etc/dhcpcd.conf", "interface wlan0\n")
        self._write("etc/resolv.conf", "nameserver 127.0.0.1\n")
        finder = ConfigFileFinderHostapd()
        result = finder.check_for_config_files_in_standard_location(self.file_system)
        self.assertIsNotNone(result)
        manifest, temp_location = result
        self.temp_locations.append(temp_location)
        self.assertEqual(manifest["serviceName"], "hostapd")
        self.assertListEqual(
            [(entry["fileName"], entry["defaultFileName"], entry["configFileType"])
             for entry in manifest["configFileList"]],
            [("hostapd.conf", "hostapd.conf", "hostapd")]
        )

    def test_prime_rl(self):
        """
        prime-rl configurations are found by the entrypoint they are named after, if
        they look like prime-rl configurations, or by their `mode` field. Other TOML
        files, including other projects' files named like an entrypoint and the
        hardware overlays of the prime-rl recipes, are ignored.
        """
        self._write("examples/reverse-text/rl.toml",
                    'mode = "rl"\n\n[model]\nname = "x"\n\n[orchestrator]\nbatch_size = 8\n')
        self._write("examples/reverse-text/sft.toml",
                    '[model]\nname = "x"\n\n[[data.source]]\nname = "d"\n'
                    '\n[[eval.source]]\nenv.taskset.id = "reverse-text"\n')
        self._write("examples/reverse-text/eval.toml",
                    '# Local eval\n#\n#   uv run eval @ examples/reverse-text/eval.toml\n'
                    'model = "x"\n\n[client]\nbase_url = "http://localhost:8000/v1"\n')
        self._write("recipes/glm/infer.toml", '[slurm]\n\n[vllm]\nmodel = "zai-org/GLM"\n')
        self._write("recipes/glm/sft_lora.toml", '[model]\nname = "x"\n\n[trainer.model.lora]\n')
        self._write("recipes/glm/inference-fp8.toml", '[vllm]\nmodel = "zai-org/GLM"\n')
        self._write("recipes/glm/distill.toml", 'mode = "sft"\n\n[model]\nname = "x"\n')
        self._write("recipes/glm/gpu/rl/h200.toml",
                    '#   uv run rl @ recipes/glm/rl.toml @ recipes/glm/gpu/rl/h200.toml\n'
                    '\n[deployment]\nnum_train_nodes = 2\n\n[trainer.model]\ncp = 4\n')
        self._write("dev/setup/sft.toml",
                    'max_steps = 5\n\n[model]\nname = "x"\n\n[data.fake]\nbatch_size = 2\n')
        self._write("other/rl.toml", '[agent]\nlearning_rate = 0.1\n')
        self._write("other/eval.toml", '[metrics]\naccuracy = true\n')
        self._write("pyproject.toml", '[project]\nname = "x"\nmode = "rl"\n')
        self._write("site/netlify.toml", '[build]\ncommand = "make"\n')
        self.assertSetEqual(self._found(ConfigFileFinderPrimeRl()), {
            ("examples/reverse-text/rl.toml", "rl.toml"),
            ("examples/reverse-text/sft.toml", "sft.toml"),
            ("examples/reverse-text/eval.toml", "eval.toml"),
            ("recipes/glm/infer.toml", "infer.toml"),
            ("recipes/glm/sft_lora.toml", "sft.toml"),
            ("recipes/glm/inference-fp8.toml", "infer.toml"),
            ("recipes/glm/distill.toml", "sft.toml"),
            ("dev/setup/sft.toml", "sft.toml"),
        })

    def test_jenkins(self):
        """
        Only the main Jenkins configuration and configuration-as-code files are
        found, not job configurations or YAML files mentioning Jenkins.
        """
        self._write("jenkins_home/config.xml", "<?xml version='1.1'?>\n<hudson>\n</hudson>\n")
        self._write("jenkins_home/jobs/build/config.xml", "<?xml version='1.1'?>\n<project/>\n")
        self._write("jenkins_home/jenkins.yaml", "jenkins:\n  systemMessage: hi\n")
        self._write("compose/docker-compose.yml", "services:\n  jenkins:\n    image: jenkins\n")
        self.assertSetEqual(self._found(ConfigFileFinderJenkins()), {
            ("jenkins_home/config.xml", "config.xml"),
            ("jenkins_home/jenkins.yaml", "config.yml"),
        })

    def test_azure_resource_manager(self):
        """
        Only ARM deployment templates are found, not their parameter files or other
        JSON files.
        """
        schema_base = "https://schema.management.azure.com/schemas/2019-04-01/"
        self._write("infra/storage.json", json.dumps({
            "$schema": schema_base + "deploymentTemplate.json#", "resources": []
        }))
        self._write("infra/storage.parameters.json", json.dumps({
            "$schema": schema_base + "deploymentParameters.json#", "parameters": {}
        }))
        self._write("infra/package.json", json.dumps({"name": "foo"}))
        finder = ConfigFileFinderAzureResourceManager()
        self.assertTrue(finder.is_cluster_service())
        self.assertSetEqual(self._found(finder), {
            ("infra/storage.json", "template.json"),
        })

    def test_druid(self):
        """
        Druid's runtime properties are found, other runtime.properties files are not.
        """
        self._write("druid/_common/common.runtime.properties", "druid.zk.service.host=zk\n")
        self._write("druid/broker/runtime.properties", "druid.service=druid/broker\n")
        self._write("other/runtime.properties", "app.name=foo\n")
        self.assertSetEqual(self._found(ConfigFileFinderDruid()), {
            ("druid/_common/common.runtime.properties", "runtime.properties"),
            ("druid/broker/runtime.properties", "runtime.properties"),
        })

    def test_solr_jaas_conf(self):
        """
        jaas.conf is only attributed to Solr next to a solrconfig.xml or in a Solr
        directory.
        """
        self._write("cores/conf/solrconfig.xml", "<config/>\n")
        self._write("cores/conf/jaas.conf", "Client {};\n")
        self._write("opt/solr/jaas.conf", "Client {};\n")
        self._write("opt/kafka/jaas.conf", "Client {};\n")
        self.assertSetEqual(self._found(ConfigFileFinderSolr()), {
            ("cores/conf/solrconfig.xml", "solrconfig.xml"),
            ("cores/conf/jaas.conf", "jaas.conf"),
            ("opt/solr/jaas.conf", "jaas.conf"),
        })

    def test_nifi_bootstrap_conf(self):
        """
        bootstrap.conf is only attributed to NiFi next to a nifi.properties.
        """
        self._write("app/conf/nifi.properties", "nifi.web.https.port=8443\n")
        self._write("app/conf/bootstrap.conf", "java=java\n")
        self._write("elsewhere/bootstrap.conf", "foo=bar\n")
        self.assertSetEqual(self._found(ConfigFileFinderNifi()), {
            ("app/conf/nifi.properties", "nifi.properties"),
            ("app/conf/bootstrap.conf", "bootstrap.conf"),
        })

    def test_nifi_standard_location_includes_bootstrap_conf(self):
        """
        In the standard location of the official image, bootstrap.conf is found
        together with nifi.properties.
        """
        self._write("opt/nifi/nifi-current/conf/nifi.properties", "nifi.web.https.port=8443\n")
        self._write("opt/nifi/nifi-current/conf/bootstrap.conf", "java=java\n")
        self._write("opt/nifi/nifi-current/conf/logback.xml", "<configuration/>\n")
        self.assertSetEqual(self._found(ConfigFileFinderNifi()), {
            ("opt/nifi/nifi-current/conf/nifi.properties", "nifi.properties"),
            ("opt/nifi/nifi-current/conf/bootstrap.conf", "bootstrap.conf"),
        })

    def test_hadoop_family_shared_configuration_directory(self):
        """
        In a configuration directory shared by HDFS and YARN, the files which are not
        specific to a service are attributed to HDFS only, while the Ranger plugin
        configurations go to the service they configure.
        """
        for file_name in ["core-site.xml", "hdfs-site.xml", "yarn-site.xml",
                          "ssl-client.xml", "hadoop-policy.xml", "kafka-client.conf",
                          "ranger-hdfs-security.xml", "ranger-yarn-audit.xml",
                          "log4j.properties"]:
            self._write(f"etc/hadoop/conf/{file_name}", "<configuration/>\n")
        self.assertSetEqual(self._found(ConfigFileFinderHadoop()), {
            ("etc/hadoop/conf/core-site.xml", "core-site.xml"),
            ("etc/hadoop/conf/hdfs-site.xml", "hdfs-site.xml"),
            ("etc/hadoop/conf/ssl-client.xml", "ssl-client.xml"),
            ("etc/hadoop/conf/hadoop-policy.xml", "hadoop-policy.xml"),
            ("etc/hadoop/conf/kafka-client.conf", "kafka-client.conf"),
            ("etc/hadoop/conf/ranger-hdfs-security.xml", "ranger-hdfs-security.xml"),
        })
        self.assertSetEqual(self._found(ConfigFileFinderYarn()), {
            ("etc/hadoop/conf/yarn-site.xml", "yarn-site.xml"),
            ("etc/hadoop/conf/ranger-yarn-audit.xml", "ranger-yarn-audit.xml"),
        })

    def test_hadoop_family_own_configuration_directory(self):
        """
        A service with a configuration directory of its own gets the shared files in
        there, but not the ones of a directory without its main configuration file.
        """
        self._write("hive/conf/hive-site.xml", "<configuration/>\n")
        self._write("hive/conf/ssl-client.xml", "<configuration/>\n")
        self._write("hive/conf/ranger-hive-security.xml", "<configuration/>\n")
        self._write("misc/ssl-client.xml", "<configuration/>\n")
        self.assertSetEqual(self._found(ConfigFileFinderHive()), {
            ("hive/conf/hive-site.xml", "hive-site.xml"),
            ("hive/conf/ssl-client.xml", "ssl-client.xml"),
            ("hive/conf/ranger-hive-security.xml", "ranger-hive-security.xml"),
        })

    def test_ranger_does_not_take_kafka_client_conf(self):
        """
        The back-end checks kafka-client.conf for the services using Ranger plugins,
        but not for Ranger itself.
        """
        self._write("ranger/conf/ranger-admin-site.xml", "<configuration/>\n")
        self._write("ranger/conf/kafka-client.conf", "foo\n")
        self._write("ranger/conf/ssl-server.xml", "<configuration/>\n")
        self.assertSetEqual(self._found(ConfigFileFinderRanger()), {
            ("ranger/conf/ranger-admin-site.xml", "ranger-admin-site.xml"),
            ("ranger/conf/ssl-server.xml", "ssl-server.xml"),
        })

    def test_atlas_kafka_client_conf(self):
        """
        Atlas talks to Kafka, and its kafka-client.conf is checked by the back-end.
        """
        self._write("atlas/conf/atlas-application.properties",
                    "atlas.notification.embedded=false\n")
        self._write("atlas/conf/kafka-client.conf", "KafkaClient {};\n")
        self.assertSetEqual(self._found(ConfigFileFinderAtlas()), {
            ("atlas/conf/atlas-application.properties", "atlas-application.properties"),
            ("atlas/conf/kafka-client.conf", "kafka-client.conf"),
        })
