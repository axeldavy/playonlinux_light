#!/usr/bin/python3
# -*- coding: utf-8 -*-

# Copyright (C) 2007 Pâris Quentin
# Copyright (C) 2007-2010 PlayOnLinux Team

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 2 of the License, or
# (at your option) any later version.

# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the
# GNU General Public License for more details.

# You should have received a copy of the GNU General Public License along
# with this program; if not, write to the Free Software Foundation, Inc.,
# 51 Franklin Street, Fifth Floor, Boston, MA 02110-1301 USA.

import asyncio
import dearcygui as dcg
import imageio
import os
import natsort
import shutil
import subprocess
import traceback
from typing import Any

from context import POLContext, create_context
import lib.Variables as Variables
import lib.lng
import lib.playonlinux as playonlinux
from wine_versions.WineVersionsFetcher import WineVersionFetcher
from wine_versions.WineVersionsNotebook import WineVersionsNotebook
from wine_versions.WineVersionsTools import fetchUserOS, fetch_supported_archs

lib.lng.Lang()


class WineVersionsWindow(dcg.Window):
    """
    Main window for managing Wine versions in PlayOnLinux.
    
    This window allows users to view, install, and remove different versions
    of Wine for various architectures. It provides a tabbed interface for
    managing both available and installed Wine versions.
    """
    
    def __init__(self, context: POLContext, **kwargs) -> None:
        """
        Initialize the Wine Versions window.
        
        Args:
            parent: Parent window widget
            id: Window identifier
            title: Window title text
        """
        super().__init__(context, primary=True, **kwargs)
        self.wine_version_fetcher: WineVersionFetcher = WineVersionFetcher(fetchUserOS())

        self.notebook: WineVersionsNotebook = WineVersionsNotebook(context, parent=self)

        for available_arch in fetch_supported_archs():
            self.notebook.add_architecture_tab(available_arch)

        self.last_checksum: int | None = None
        self.notebook.on_install_handler = self.install_wine_version
        self.notebook.on_remove_handler = self.remove_wine_version

        context.queue.submit_threadsafe(self.detect_changes)

    def on_available_wine_versions_downloaded(self, versions_per_architecture: dict[str, list[dict[str, Any]]]) -> None:
        """
        Handle the completion of available Wine versions download.
        
        Args:
            versions_per_architecture: Dictionary mapping architecture names to lists
                                     of version dictionaries containing version metadata
        """
        for architecture in versions_per_architecture:
            if architecture in fetch_supported_archs():
                available_versions = []
                for version in versions_per_architecture[architecture]:
                    available_versions.append(version["name"])

                available_versions.sort(key=natsort.natsort_keygen())
                available_versions.reverse()
                available_versions = available_versions[:]

                for version in available_versions:
                    self.context.queue.submit_threadsafe(self.notebook.add_available_version, architecture, version)

    def on_installed_wine_versions_downloaded(self, versions_per_architecture: dict[str, list[dict[str, Any]]]) -> None:
        """
        Handle the completion of installed Wine versions download.
        
        Args:
            versions_per_architecture: Dictionary mapping architecture names to lists
                                     of version dictionaries containing version metadata
        """
        for architecture in versions_per_architecture:
            if architecture in fetch_supported_archs():
                installed_versions = []
                for version in versions_per_architecture[architecture]:
                    installed_versions.append(version["name"])

                installed_versions.sort(key=natsort.natsort_keygen())
                installed_versions.reverse()
                installed_versions = installed_versions[:]

                for version in installed_versions:
                    self.context.queue.submit_threadsafe(self.notebook.add_installed_version, architecture, version)

    def handle_error(self, error: Exception) -> None:
        """
        Handle errors that occur during Wine version operations.
        
        Args:
            error: The exception that occurred
        """
        dcg.os.show_message_box(self.context, title="Wine Version Error", message="\n".join(traceback.format_exception(error)))

    def refresh(self) -> None:
        """
        Refresh the list of available and installed Wine versions.
        
        This method cleans the current version lists and fetches updated
        information from the remote repositories and local installations.
        """
        for available_arch in fetch_supported_archs():
            self.notebook.clean_version_of_architecture(available_arch)

        self.wine_version_fetcher.fetch_all_available_wine_version(self.on_available_wine_versions_downloaded, self.handle_error)
        self.wine_version_fetcher.fetch_all_installed_wine_version(self.on_installed_wine_versions_downloaded, self.handle_error)

    async def detect_changes(self) -> None:
        """
        Detect changes in installed Wine versions and refresh if needed.
        
        This method is called periodically by a timer to check if the
        installed Wine versions have changed and triggers a refresh if so.
        
        Args:
            event: Timer event that triggered this method
        """
        while self.context.running:
            checksum = self.wine_version_fetcher.calculate_installed_hash()

            if self.last_checksum != checksum:
                self.last_checksum = checksum
                self.refresh()

            await asyncio.sleep(1)  # Sleep for a while before checking again


    def remove_wine_version(self, architecture: str, version: str) -> None:
        """
        Remove a specific Wine version for a given architecture.
        
        Prompts the user for confirmation before removing the version.
        Shows a warning if the version is currently in use by any wine prefix.
        
        Args:
            architecture: The target architecture (e.g., 'x86', 'amd64')
            version: The Wine version to remove
        """
        used_version = self.checkVersionUse(architecture)  # Get the set of wine version used by wineprefix
        message = _('Are you sure you want to delete wine {0}?').format(version)
        if version in used_version:
            message += "\n" + _('This version is CURRENTLY IN USE')
        with dcg.Window(self.context, popup=True, label=_('Confirm Removal')) as popup:
            dcg.Text(self.context, value=message)
            with dcg.HorizontalLayout(self.context, alignment_mode=dcg.Alignment.CENTER):
                def on_yes(architecture: str = architecture, version: str = version) -> None:
                    shutil.rmtree(Variables.playonlinux_rep + "/wine/" + fetchUserOS() + "-" + architecture + "/" + version)
                    popup.delete_item()
                dcg.Button(self.context, label=_('Yes'), callback=on_yes)
                dcg.Button(self.context, label=_('No'), callback=popup.delete_item)


    def install_wine_version(self, architecture: str, version: str) -> None:
        """
        Install a specific Wine version for a given architecture.
        
        Args:
            architecture: The target architecture (e.g., 'x86', 'amd64')
            version: The Wine version to install
        """
        print("%s of architecture %s will be installed " % (version, architecture))
        subprocess.Popen(["bash", Variables.playonlinux_env + "/bash/install_wver", version, architecture])


    def checkVersionUse(self, arch: str) -> set[str]:
        """
        Check which Wine versions are currently in use by wine prefixes.
        
        Args:
            arch: The architecture to check for
            
        Returns:
            Set of Wine version names that are currently in use
        """
        used_versions = set([])
        prefixes = os.listdir(Variables.playonlinux_rep + "/wineprefix/")  # List of wineprefix
        prefixes.remove('default')  # Remove 'default' (no wine version use by it)
        for prefix in prefixes:
            if playonlinux.GetSettings("ARCH", prefix) == arch:
                wine_version = playonlinux.GetSettings("VERSION", prefix)
                used_versions.add(wine_version)
        return (used_versions)


    def Destroy(self) -> bool:
        """
        Clean up resources when destroying the window.
        
        Returns:
            True if the window was successfully destroyed
        """
        self.context.running = False
        return True

def create_wine_versions_window(parent: Any, id: int, title: str, **kwargs) -> WineVersionsWindow:
    context: POLContext = create_context()
    window = WineVersionsWindow(context, **kwargs)
    icon = imageio.imread(Variables.playonlinux_env + "/etc/playonlinux.png")
    context.viewport.icon = icon
    context.viewport.close_callback = window.Destroy
    context.configure(title=title, width=400 + Variables.windows_add_size, height=750)
    context.start()
    return window
