"""
Tests for the ConfigFileFinderByFileName base class.
"""

import gc
import inspect
import os
import shutil
import tempfile
import unittest
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec, file_content_matches
from coguard_cli.discovery.config_file_finder_factory import config_file_finder_factory

def make_sample_finder_class():
    """
    Creates a finder for a made-up service, exercising all features of the base
    class. It is created per test, since every subclass of `ConfigFileFinder` which
    is alive is picked up by the factory, and the made-up service must not leak into
    other tests.
    """
    class ConfigFileFinderSample(ConfigFileFinderByFileName):
        """
        A finder for a made-up service.
        """

        FILE_SPECS = [
            FileSpec("sample.conf", "sample.conf", "properties"),
            FileSpec(r".*\.smp", "sample.conf", "properties",
                     content_regex=r"^sample\s*=\s*yes"),
            FileSpec("helper.conf", "helper.conf", "custom",
                     companion_only=True, path_hint="sample"),
            FileSpec("shared.xml", os.path.basename, "xml",
                     companion_only=True, unless_sibling_regex=r"other-site\.xml"),
        ]

        STANDARD_LOCATIONS = ['/etc/sample/sample.conf']

        def get_service_name(self) -> str:
            return 'sample'

    return ConfigFileFinderSample

class TestConfigFileFinderByFileName(unittest.TestCase):
    """
    The class for testing the ConfigFileFinderByFileName base class.
    """

    def setUp(self):
        self.finder_class = make_sample_finder_class()
        self.file_system = tempfile.mkdtemp()
        self.temp_locations = []

    def tearDown(self):
        shutil.rmtree(self.file_system, ignore_errors=True)
        for temp_location in self.temp_locations:
            shutil.rmtree(temp_location, ignore_errors=True)
        # Unregisters the made-up service from the factory again.
        del self.finder_class
        gc.collect()

    def _write(self, relative_path, content="# placeholder\n"):
        path = os.path.join(self.file_system, relative_path)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8') as file:
            file.write(content)
        return path

    def _search(self):
        results = self.finder_class().check_for_config_files_filesystem_search(
            self.file_system
        )
        self.temp_locations.extend(temp_location for _, temp_location in results)
        return results

    @staticmethod
    def _found_files(results):
        return sorted(
            (entry["subPath"], entry["fileName"], entry["defaultFileName"],
             entry["configFileType"])
            for manifest, _ in results
            for entry in manifest["configFileList"]
        )

    def test_files_are_found_by_name_and_copied(self):
        """
        Files matching a specification are found, and copied to the temporary location.
        """
        self._write("a/conf/sample.conf")
        results = self._search()
        self.assertEqual(len(results), 1)
        manifest, temp_location = results[0]
        self.assertEqual(manifest["serviceName"], "sample")
        self.assertListEqual(
            self._found_files(results),
            [("./a/conf", "sample.conf", "sample.conf", "properties")]
        )
        self.assertTrue(os.path.exists(os.path.join(temp_location, "a", "conf", "sample.conf")))

    def test_files_are_grouped_by_sub_path(self):
        """
        Files of separate installations end up in separate manifest entries.
        """
        self._write("a/conf/sample.conf")
        self._write("b/conf/sample.conf")
        self.assertEqual(len(self._search()), 2)

    def test_content_regex(self):
        """
        Files with a content check are only found if the content matches.
        """
        self._write("a/conf/good.smp", "sample = yes\n")
        self._write("a/conf/bad.smp", "sample = no\n")
        self.assertListEqual(
            self._found_files(self._search()),
            [("./a/conf", "good.smp", "sample.conf", "properties")]
        )

    def test_companion_next_to_primary_file(self):
        """
        Companion files are found if they reside next to a primary file.
        """
        self._write("a/conf/sample.conf")
        self._write("a/conf/helper.conf")
        self.assertIn(
            ("./a/conf", "helper.conf", "helper.conf", "custom"),
            self._found_files(self._search())
        )

    def test_companion_on_its_own_is_ignored(self):
        """
        Companion files without a primary file next to them are ignored.
        """
        self._write("a/conf/helper.conf")
        self._write("b/conf/sample.conf")
        self.assertListEqual(
            self._found_files(self._search()),
            [("./b/conf", "sample.conf", "sample.conf", "properties")]
        )

    def test_companion_with_path_hint(self):
        """
        Companion files are found within a directory matching the path hint.
        """
        self._write("opt/Sample-1.0/helper.conf")
        self.assertListEqual(
            self._found_files(self._search()),
            [("./opt/Sample-1.0", "helper.conf", "helper.conf", "custom")]
        )

    def test_path_hint_ignores_the_scanned_folder_itself(self):
        """
        The path hint is only compared with the path inside the scanned folder.
        """
        self.file_system = os.path.join(self.file_system, "sample_project")
        self._write("conf/helper.conf")
        self.assertListEqual(self._search(), [])

    def test_unless_sibling_regex(self):
        """
        Files are not attributed to the service if a sibling marks them as belonging
        to another service.
        """
        self._write("a/conf/sample.conf")
        self._write("a/conf/shared.xml")
        self._write("b/conf/sample.conf")
        self._write("b/conf/shared.xml")
        self._write("b/conf/other-site.xml")
        found = self._found_files(self._search())
        self.assertIn(("./a/conf", "shared.xml", "shared.xml", "xml"), found)
        self.assertNotIn(("./b/conf", "shared.xml", "shared.xml", "xml"), found)

    def test_standard_location_includes_siblings(self):
        """
        A file in the standard location is found together with its companion files.
        """
        self._write("etc/sample/sample.conf")
        self._write("etc/sample/helper.conf")
        self._write("etc/sample/unrelated.conf")
        result = self.finder_class().check_for_config_files_in_standard_location(
            self.file_system
        )
        self.assertIsNotNone(result)
        self.temp_locations.append(result[1])
        self.assertListEqual(
            self._found_files([result]),
            [("./etc/sample", "helper.conf", "helper.conf", "custom"),
             ("./etc/sample", "sample.conf", "sample.conf", "properties")]
        )

    def test_standard_location_not_existing(self):
        """
        Nothing is returned if there is nothing in the standard locations.
        """
        self.assertIsNone(
            self.finder_class().check_for_config_files_in_standard_location(
                self.file_system
            )
        )

    def test_absolute_symlinks_are_resolved_inside_the_file_system(self):
        """
        An absolute symlink is resolved within the scanned file system, not on the
        machine running the scan.
        """
        self._write("etc/real/target.smp", "sample = yes\n")
        os.makedirs(os.path.join(self.file_system, "a", "conf"))
        os.symlink("/etc/real/target.smp",
                   os.path.join(self.file_system, "a", "conf", "link.smp"))
        results = self._search()
        found = self._found_files(results)
        self.assertIn(("./a/conf", "link.smp", "sample.conf", "properties"), found)
        self.assertIn(("./etc/real", "target.smp", "sample.conf", "properties"), found)

    def test_broken_symlink_does_not_drop_the_group(self):
        """
        A symlink which does not lead to a file is ignored, while the other files of
        the same group are still reported.
        """
        self._write("a/conf/sample.conf")
        os.symlink("/does/not/exist.smp",
                   os.path.join(self.file_system, "a", "conf", "broken.smp"))
        self.assertListEqual(
            self._found_files(self._search()),
            [("./a/conf", "sample.conf", "sample.conf", "properties")]
        )

    def test_no_call_command_analysis(self):
        """
        Services found by file name do not analyze the call command.
        """
        self.assertListEqual(
            self.finder_class().check_call_command_in_container(
                self.file_system,
                {"Config": {"Cmd": ["sample", "/etc/sample/sample.conf"]}}
            ),
            []
        )

    def test_file_content_matches_unreadable_file(self):
        """
        A file which cannot be read does not match.
        """
        self.assertFalse(file_content_matches(
            os.path.join(self.file_system, "missing"), ".*"
        ))

    def test_is_not_a_cluster_service_by_default(self):
        """
        Services are machine services unless declared otherwise.
        """
        self.assertFalse(self.finder_class().is_cluster_service())

    def test_factory_skips_the_abstract_base_class(self):
        """
        The factory yields the finders inheriting from the base class, but not the
        base class itself.
        """
        self.assertTrue(inspect.isabstract(ConfigFileFinderByFileName))
        finder_types = [type(finder) for finder in config_file_finder_factory()]
        self.assertNotIn(ConfigFileFinderByFileName, finder_types)
        self.assertIn(self.finder_class, finder_types)

    def test_made_up_service_does_not_leak_into_the_factory(self):
        """
        Once a test is done, the made-up service is not yielded by the factory anymore.
        """
        self.tearDown()
        self.assertNotIn(
            'sample',
            [finder.get_service_name() for finder in config_file_finder_factory()]
        )
        self.setUp()
