"""
This module contains the class to find OpenVPN configurations
inside a folder structure.
"""

from coguard_cli.discovery.config_file_finder_abc import ConfigFileFinder
from coguard_cli.discovery.config_file_finder_by_file_name import \
    ConfigFileFinderByFileName, FileSpec, file_content_matches

# The names `server.conf` and `client.conf` are too generic to identify OpenVPN on their
# own. Every OpenVPN configuration needs to declare its virtual network device though.
OPENVPN_DEVICE_REGEX = r"^\s*dev\s+(tun|tap)"

def openvpn_default_file_name(file_path: str) -> str:
    """
    OpenVPN configurations are either server or client configurations, which is
    determined by the presence of the `client` directive.
    """
    if file_path.endswith(".ovpn") or \
       file_content_matches(file_path, r"^\s*(client|tls-client)\s*$"):
        return "client.conf"
    return "server.conf"

class ConfigFileFinderOpenvpn(ConfigFileFinderByFileName):
    """
    The class to find OpenVPN configuration files within a file system.
    """

    FILE_SPECS = [
        FileSpec(
            r".*\.(conf|ovpn)",
            openvpn_default_file_name,
            "properties",
            content_regex=OPENVPN_DEVICE_REGEX
        )
    ]

    STANDARD_LOCATIONS = [
        '/etc/openvpn/server.conf',
        '/etc/openvpn/server/server.conf',
        '/etc/openvpn/client.conf',
        '/etc/openvpn/client/client.conf'
    ]

    def get_service_name(self) -> str:
        """
        See the documentation of ConfigFileFinder for reference.
        """
        return 'openvpn'

ConfigFileFinder.register(ConfigFileFinderOpenvpn)
