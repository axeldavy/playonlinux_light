from collections.abc import Callable
import json
import os
import threading
import traceback
from typing import Any

import requests
from pathlib import Path

from lib import Variables
from wine_versions.WineVersionsTools import fetchUserOS, fetch_supported_archs


class WineVersionFetcher:
    """
    Fetches available Wine versions from remote server and manages local installations.
    
    This class handles both remote Wine version discovery and local installation tracking
    using modern HTTP operations with proper error handling.
    """
    
    def __init__(self, operating_system: str) -> None:
        self.operating_system = operating_system

    def fetch_all_available_wine_version(self, callback: Callable, error: Callable) -> None:
        """Fetch available Wine versions asynchronously."""
        thread = threading.Thread(
            target=self._sync_fetch_all_available_wine_versions, 
            args=(callback, error)
        )
        thread.start()

    def _sync_fetch_all_available_wine_versions(self, callback: Callable, error: Callable) -> None:
        """
        Synchronously fetch Wine versions from remote server using modern HTTP client.
        
        Uses requests library for robust HTTP handling with proper SSL verification,
        timeouts, and error handling.
        """
        wine_version_url = f"https://phoenicis.playonlinux.com/index.php/wine?os={self.operating_system}"
        print(f"Downloading {wine_version_url}")
        
        try:
            # Configure session with proper headers and SSL verification
            session = requests.Session()
            session.headers.update({'User-Agent': Variables.userAgent})
            
            # Use requests with proper timeout and SSL verification
            response = session.get(
                wine_version_url,
                timeout=10,  # Increased timeout for better reliability
                verify=True  # Enable SSL verification by default
            )
            response.raise_for_status()  # Raise exception for HTTP error statuses
            
            callback(self._convert_phoenicis_wine_versions_to_v4(response.json()))
            
        except requests.exceptions.Timeout:
            error("Timeout: Failed to fetch Wine versions within timeout period")
        except requests.exceptions.ConnectionError:
            error("Connection Error: Failed to connect to Wine versions server")
        except requests.exceptions.HTTPError as e:
            error(f"HTTP Error: {e.response.status_code} - {e.response.reason}")
        except requests.exceptions.RequestException as e:
            error(f"Request Error: {str(e)}")
        except json.JSONDecodeError:
            error("JSON Error: Invalid response format from Wine versions server")
        except Exception as e:
            error(f"Unexpected error: {traceback.format_exc()}")

    def _sync_fetch_all_installed_wine_version(self) -> dict[str, list[dict[str, str]]]:
        """
        Fetch all locally installed Wine versions using pathlib for robust path handling.
        
        Returns:
            dictionary mapping architectures to lists of installed Wine versions
        """
        architectures: dict[str, list[dict[str, str]]] = {}
        
        for architecture in fetch_supported_archs():
            wine_folder = f"{fetchUserOS()}-{architecture}"
            wine_path = Path(Variables.playonlinux_rep) / "wine" / wine_folder

            if wine_path.exists() and wine_path.is_dir():
                try:
                    # Use pathlib for robust directory iteration
                    available_versions = [
                        {"name": item.name}
                        for item in wine_path.iterdir()
                        if item.is_dir() and item.name != "installing"
                    ]
                except OSError:
                    # Handle potential permission or I/O errors
                    available_versions = []
            else:
                available_versions = []

            if architecture not in architectures:
                architectures[architecture] = []

            architectures[architecture] += available_versions
            
        return architectures

    def fetch_all_installed_wine_version(self, callback: Callable, error: Callable) -> None:
        """Fetch all installed Wine versions asynchronously with error handling."""
        try:
            architectures = self._sync_fetch_all_installed_wine_version()
            callback(architectures)
        except Exception as e:
            error(f"Error fetching installed Wine versions: {traceback.format_exc()}")

    def _convert_phoenicis_wine_versions_to_v4(self, wine_distributions: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        """
        Convert versions from Phoenicis format into POL/POM 4 compatible format.
        
        Args:
            wine_distributions: list of Wine distribution data from Phoenicis API
            
        Returns:
            dictionary mapping architectures to Wine version information
        """
        architectures: dict[str, list[dict[str, Any]]] = {}
        
        for wine_distribution in wine_distributions:
            name = wine_distribution["name"]
            name_parts = name.split("-")
            
            if len(name_parts) < 3:
                continue  # Skip malformed distribution names
                
            architecture = name_parts[2]
            distribution = name_parts[0]

            if architecture not in architectures:
                architectures[architecture] = []

            for package in wine_distribution.get("packages", []):
                if distribution == "upstream":
                    package_name = package["version"]
                else:
                    package_name = f"{package['version']}-{distribution}"

                architectures[architecture].append({
                    "name": package_name,
                    "architecture": architecture,
                    "sha1sum": package.get("sha1sum", ""),
                    "url": package.get("url", "")
                })

        return architectures

    def calculate_installed_hash(self) -> int:
        """Calculate hash of installed Wine versions for change detection."""
        return hash(json.dumps(self._sync_fetch_all_installed_wine_version(), sort_keys=True))


