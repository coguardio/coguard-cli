"""
Tests for the functions in the ConfigFileFinderKerberos class
"""

import os
import shutil
import tempfile
import unittest
import unittest.mock
from coguard_cli.discovery.config_file_finders.config_file_finder_kerberos \
    import ConfigFileFinderKerberos

class TestConfigFileFinderKerberos(unittest.TestCase):
    """
    The class for testing the ConfigFileFinderKerberos module
    """

    def test_get_service_name(self):
        """
        Tests that the correct service name is being returned.
        """
        self.assertEqual(ConfigFileFinderKerberos().get_service_name(), "kerberos")

    def test_check_for_config_files_in_standard_location_not_existing(self):
        """
        This checks for the standard location test and sees if the file is
        existent or not.
        """
        with unittest.mock.patch(
                "os.path.exists",
                new_callable=lambda: lambda location: False):
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            self.assertIsNone(
                config_file_finder_kerberos.check_for_config_files_in_standard_location(
                    "foo"
                )
            )

    def test_check_for_config_files_in_standard_location_existing(self):
        """
        This checks that krb5.conf and kdc.conf in their standard locations are
        found and reported as one Kerberos service.
        """
        with tempfile.TemporaryDirectory() as file_system:
            os.makedirs(os.path.join(file_system, "etc", "krb5kdc"))
            for file_path in ["etc/krb5.conf", "etc/krb5kdc/kdc.conf"]:
                with open(os.path.join(file_system, file_path), 'w', encoding='utf-8') as file:
                    file.write("[libdefaults]\n")
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            result = config_file_finder_kerberos.check_for_config_files_in_standard_location(
                file_system
            )
            self.assertIsNotNone(result)
            manifest, temp_location = result
            self.assertListEqual(
                sorted((entry["fileName"], entry["defaultFileName"], entry["subPath"])
                       for entry in manifest["configFileList"]),
                [("kdc.conf", "kdc.conf", "./etc/krb5kdc"),
                 ("krb5.conf", "krb5.conf", "./etc")]
            )
            self.assertTrue(os.path.exists(os.path.join(temp_location, "etc", "krb5.conf")))
            self.assertTrue(
                os.path.exists(os.path.join(temp_location, "etc", "krb5kdc", "kdc.conf"))
            )
            shutil.rmtree(temp_location)

    def test_check_for_config_files_filesystem_search_not_existing(self):
        """
        This checks for the standard location test and sees if the file is
        existent or not.
        """
        with unittest.mock.patch(
                "os.walk",
                new_callable=lambda: lambda location: [("etc", [], ["bla.txt"])]):
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            result = config_file_finder_kerberos.check_for_config_files_filesystem_search(
                "foo"
            )
            self.assertListEqual(result, [])

    def test_check_for_config_files_filesystem_search_existing(self):
        """
        This checks that krb5.conf and kdc.conf are found anywhere in the file system,
        and that files in the same directory are grouped into one service.
        """
        with tempfile.TemporaryDirectory() as file_system:
            os.makedirs(os.path.join(file_system, "conf"))
            os.makedirs(os.path.join(file_system, "other"))
            for file_path in ["conf/krb5.conf", "conf/kdc.conf", "other/krb5.conf"]:
                with open(os.path.join(file_system, file_path), 'w', encoding='utf-8') as file:
                    file.write("[libdefaults]\n")
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            result = config_file_finder_kerberos.check_for_config_files_filesystem_search(
                file_system
            )
            self.assertEqual(len(result), 2)
            file_lists = sorted(
                sorted(entry["defaultFileName"] for entry in manifest["configFileList"])
                for manifest, _ in result
            )
            self.assertListEqual(file_lists, [["kdc.conf", "krb5.conf"], ["krb5.conf"]])
            for _, temp_location in result:
                shutil.rmtree(temp_location)

    def test_create_temp_location_and_manifest_entry(self):
        """
        Testing the creation of temporary locations and manifest entries.
        """
        def new_callable(prefix="/tmp"):
            return "/tmp/foo"
        with unittest.mock.patch(
                'tempfile.mkdtemp',
                new_callable=lambda: new_callable), \
             unittest.mock.patch(
                 'shutil.copy'
             ), \
             unittest.mock.patch(
                 'os.makedirs'
             ), \
             unittest.mock.patch(
                 ("coguard_cli.discovery.config_file_finders."
                  "extract_include_directives")
             ), \
             unittest.mock.patch(
                 'os.path.exists',
                 new_callable=lambda: lambda x: True
             ):
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            result = config_file_finder_kerberos._create_temp_location_and_manifest_entry(
                '/',
                '/foo'
            )
            self.assertEqual(result[1], "/tmp/foo")
            self.assertEqual(result[0]["serviceName"], "kerberos")

    def test_check_call_command_in_container_no_entrypoint_or_cmd(self):
        """
        The function to test the attempted extraction of the krb5.conf
        location from call commands.
        """
        config_file_finder_kerberos = ConfigFileFinderKerberos()
        result = config_file_finder_kerberos.check_call_command_in_container(
            "/",
            {
                "Config": {
                    "WorkingDir": ""
                }
            }
        )
        self.assertListEqual(result, [])

    def test_check_call_command_in_container(self):
        """
        The function to test the attempted extraction of the krb5.conf
        location from call commands.
        """
        with unittest.mock.patch(
                'builtins.open',
                unittest.mock.mock_open(read_data="kadmin /etc/krb5.conf")), \
             unittest.mock.patch(
                 'os.path.exists',
                 new_callable = lambda: lambda x: True
             ), \
             unittest.mock.patch(
                 ("coguard_cli.discovery.config_file_finders.config_file_"
                  "finder_kerberos.ConfigFileFinderKerberos._create_temp_"
                  "location_and_manifest_entry"),
                 new_callable=lambda: lambda a, b, c: ({"foo": "bar"}, "/etc/bar")
             ):
            config_file_finder_kerberos = ConfigFileFinderKerberos()
            result = config_file_finder_kerberos.check_call_command_in_container(
                "/",
                {
                    "Config": {
                        "Cmd": [
                            "/bin/sh",
                            "-c",
                            "npm start --prefix $HOME_FOLDER/build"
                        ],
                        "WorkingDir": "",
                        "Entrypoint": [
                            "/docker-entrypoint.sh"
                        ],
                    }
                }
            )
            self.assertEqual(result[0][0]["foo"], "bar")
            self.assertEqual(result[0][1], "/etc/bar")
