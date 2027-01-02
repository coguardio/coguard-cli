"""
Tests that the configuration file finders of the CLI are on par with the services
supported by the CoGuard back-end.

`resources/supported_services.json` is a snapshot of
`src/common_utils/supported_services.json` of the back-end. Whenever the back-end
adds a service or a mandatory file, the snapshot needs to be updated, and these
tests point out what the CLI is missing.
"""

import json
import os
import shutil
import tempfile
import unittest
from coguard_cli.discovery.config_file_finder_factory import config_file_finder_factory

SUPPORTED_SERVICES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "resources",
    "supported_services.json"
)

# The CLI identifies some services by a different name than the back-end. The name
# in the produced manifest is the back-end one; only the finder's name differs.
FINDER_NAME_BY_BACK_END_NAME = {
    "microsoft_iis": "iis",
}

# Services for which the parity of the mandatory files is not (yet) given, with the
# reason. Every entry here is a known gap, and should be removed once it is closed.
KNOWN_FILE_PARITY_GAPS = {
    "kubernetes": ("All Kubernetes files are reported as `kube-deployment.yaml`, so the "
                   "back-end rules for `kube-apiserver.yaml`, `etcd.yaml`, "
                   "`kube-controller-manager.yaml`, `kube-scheduler.yaml` and "
                   "`encryption-provider-config.yaml` do not apply. "
                   "`EncryptionConfiguration`/`KubeletConfiguration` files are not found "
                   "at all, since they have no `metadata`."),
    "pulumi": ("Pulumi stacks are exported using the Pulumi CLI from a `Pulumi.yaml`, "
               "and not found by the default file names."),
    "ansible": ("Ansible files are reported as `main.yml`. This is harmless, since the "
                "back-end rules select Ansible files via `.*.ya?ml`."),
    "github_actions": ("Workflows are only looked up in `.github/workflows` at the root "
                       "of the scanned folder, and reported as `action.yml`, which the "
                       "back-end rules select via `.*.ya?ml`."),
}

# File contents which pass the content checks of the finders. Files not listed get
# an empty-ish placeholder.
FILE_CONTENTS = {
    ("azureresourcemanager", "template.json"): json.dumps({
        "$schema": ("https://schema.management.azure.com/schemas/2019-04-01/"
                    "deploymentTemplate.json#"),
        "contentVersion": "1.0.0.0",
        "resources": []
    }),
    ("openvpn", "server.conf"): "port 1194\ndev tun\n",
    ("openvpn", "client.conf"): "client\ndev tun\nremote vpn.example.com 1194\n",
    ("apache_druid", "runtime.properties"): "druid.service=druid/broker\n",
    ("jenkins", "config.xml"): "<?xml version='1.1' encoding='UTF-8'?>\n<hudson>\n</hudson>\n",
    ("jenkins", "config.yml"): "jenkins:\n  systemMessage: hello\n",
    ("mongodb", "mongod.conf"): "net:\n  port: 27017\n",
    ("elasticsearch", "elasticsearch.yml"): "cluster.name: test\n",
    ("apache_cassandra", "cassandra.yml"): "cluster_name: test\n",
    ("cloudformation", "aws_template.yaml"): "Resources:\n  Bucket:\n    Type: AWS::S3::Bucket\n",
    ("cloudformation", "aws_template.json"): json.dumps({
        "Resources": {"Bucket": {"Type": "AWS::S3::Bucket"}}
    }),
    ("open_api", "openapi.yml"): "openapi: 3.0.0\ninfo:\n  title: test\npaths: {}\n",
    ("open_api", "openapi.json"): json.dumps({
        "openapi": "3.0.0", "info": {"title": "test"}, "paths": {}
    }),
    ("opentelemetry_collector", "config.yaml"): (
        "receivers:\n  otlp:\nexporters:\n  debug:\n"
        "service:\n  pipelines:\n    traces:\n"
        "      receivers: [otlp]\n      exporters: [debug]\n"
    ),
    # The ACL file is found through the `aclfile` directive of `redis.conf`.
    ("redis", "redis.conf"): "port 6379\naclfile /redis/conf/aclfile.conf\n",
    ("prime_rl", "rl.toml"): (
        "[model]\nname = \"Qwen/Qwen3-0.6B\"\n\n[orchestrator]\nbatch_size = 128\n"
    ),
    ("prime_rl", "sft.toml"): "mode = \"sft\"\n\n[model]\nname = \"Qwen/Qwen3-0.6B\"\n",
    ("prime_rl", "infer.toml"): "[vllm]\nmodel = \"Qwen/Qwen3-0.6B\"\n",
    ("prime_rl", "eval.toml"): (
        "mode = \"eval\"\n\n[client]\nbase_url = \"http://localhost:8000/v1\"\n"
    ),
}

def load_supported_services():
    """
    Loads the snapshot of the services supported by the back-end.
    """
    with open(SUPPORTED_SERVICES_PATH, 'r', encoding='utf-8') as services_file:
        return json.load(services_file)

class TestBackEndParity(unittest.TestCase):
    """
    The class for testing the parity between the CLI and the back-end.
    """

    def setUp(self):
        self.supported_services = load_supported_services()
        self.finders = {
            finder.get_service_name(): finder for finder in config_file_finder_factory()
        }

    def test_every_back_end_service_has_a_finder(self):
        """
        Every service the back-end supports needs a finder in the CLI.
        """
        missing = sorted(
            service_name for service_name in self.supported_services
            if FINDER_NAME_BY_BACK_END_NAME.get(service_name, service_name)
            not in self.finders
        )
        self.assertListEqual(missing, [], "Services without a configuration file finder")

    def test_cluster_service_flag_matches(self):
        """
        Cluster services in the back-end need to be cluster services in the CLI.
        """
        for service_name, service in self.supported_services.items():
            finder = self.finders[FINDER_NAME_BY_BACK_END_NAME.get(service_name, service_name)]
            self.assertEqual(
                finder.is_cluster_service(),
                service.get("isClusterService", False),
                f"The cluster service flag of {service_name} differs from the back-end"
            )

    def test_mandatory_files_are_found(self):
        """
        For every service, the mandatory files of the back-end are placed in a folder,
        and the finder is expected to report each of them with the back-end's default
        file name and configuration file type.
        """
        for service_name, service in self.supported_services.items():
            if service_name in KNOWN_FILE_PARITY_GAPS:
                continue
            with self.subTest(service=service_name):
                self._check_mandatory_files_are_found(
                    service_name,
                    service["mandatoryFilesAndTypes"]
                )

    def _check_mandatory_files_are_found(self, service_name, mandatory_files):
        finder = self.finders[FINDER_NAME_BY_BACK_END_NAME.get(service_name, service_name)]
        with tempfile.TemporaryDirectory() as file_system:
            # The service name as part of the path satisfies finders which require
            # a hint about the software in the path, e.g. for `default.conf`.
            config_dir = os.path.join(file_system, service_name, "conf")
            os.makedirs(config_dir)
            for file_name in mandatory_files:
                with open(os.path.join(config_dir, file_name), 'w', encoding='utf-8') as file:
                    file.write(FILE_CONTENTS.get((service_name, file_name), "# placeholder\n"))
            results = finder.find_configuration_files(file_system, {})
            try:
                found = {}
                for manifest, _ in results:
                    self.assertEqual(manifest["serviceName"], service_name)
                    for entry in manifest["configFileList"]:
                        # Files found through include directives are stored under a
                        # temporary name, and carry their original path as alias.
                        for name in [entry["fileName"]] + [
                                os.path.basename(alias) for alias in entry.get("aliasList", [])
                        ]:
                            found[name] = (
                                entry["defaultFileName"],
                                entry["configFileType"]
                            )
                for file_name, config_file_type in mandatory_files.items():
                    self.assertIn(file_name, found,
                                  f"{file_name} of {service_name} was not found")
                    self.assertEqual(
                        found[file_name],
                        (file_name, config_file_type),
                        f"{file_name} of {service_name} was reported differently"
                    )
            finally:
                for _, temp_location in results:
                    shutil.rmtree(temp_location, ignore_errors=True)
