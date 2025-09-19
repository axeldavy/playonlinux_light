#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
Core PlayOnLinux functionality library.

This module provides essential functions for Wine management, application execution,
configuration handling, and system integration for PlayOnLinux.

Copyright (C) 2007-2010 PlayOnLinux Team
"""

from typing import List, Optional, Dict, Any
import os
import subprocess
import shlex
import time
from pathlib import Path
import logging
import natsort
import wx

from . import Variables
from .exceptions import (
    PlayOnLinuxError, WineError, ConfigurationError, FileOperationError,
    PrefixError, handle_exception
)

# Configure logging
logger = logging.getLogger(__name__)

def winpath(script: str, path: str) -> str:
    """
    Convert a Unix/Linux path to a Windows path within a Wine prefix.
    
    This function takes a Unix path and converts it to the corresponding
    Windows path format that Wine can understand within a specific prefix.
    
    Args:
        script: Name of the script/application (used to determine prefix)
        path: Unix path to convert
        
    Returns:
        Windows-formatted path string
        
    Note: This function uses os.popen() which is deprecated. Consider using
    subprocess.run() with proper error handling instead.
    
    TODO: Add proper error handling for missing Wine installations
    TODO: Use subprocess.run() instead of os.popen() for better security
    """
    # Handle relative paths by making them absolute
    if path[0] != "/":
        working_dir = Path(os.environ["WorkingDirectory"])
        path = str(working_dir / path)
    path = str(Path(path).resolve())
    
    pref = getPrefix(script)
    ver = GetSettings('VERSION', pref)
    arch = GetSettings('ARCH', pref)
    
    if arch == "":
        arch = "x86"
    
    if ver == "":
        # Use system Wine installation
        wine_cmd = f"env WINEPREFIX='{os.environ['POL_USER_ROOT']}/wineprefix/{pref}/' 'wine' winepath -w '{path}'"
    else:
        # Use specific Wine version from PlayOnLinux
        wine_path = f"{os.environ['POL_USER_ROOT']}/wine/{Variables.os_name}-{arch}/{ver}/bin/wine"
        wine_cmd = f"env WINEPREFIX='{os.environ['POL_USER_ROOT']}/wineprefix/{pref}/' '{wine_path}' winepath -w '{path}'"
    
    return os.popen(wine_cmd).read().replace("\n", "").replace("\r", "")

def open_document(path: str, ext: str) -> None:
    """
    Open a document with its associated Wine application.
    
    This function looks up the registered application for a file extension
    and launches it using the PlayOnLinux run_app script.
    
    Args:
        path: Path to the document to open
        ext: File extension (without the dot)
        
    Note: Uses broad exception handling that could mask real errors.
    The duplicate try/except blocks suggest error handling issues.
    
    TODO: Add specific exception handling for different error types
    TODO: Use proper logging instead of duplicate exception blocks
    """
    script = GetSettings(ext, '_EXT_')
    if(script == ""):
        wx.MessageBox(_("There is nothing installed to run .{0} files.").format(ext),os.environ["APPLICATION_TITLE"], wx.OK)
    else:
        try:
            subprocess.Popen(["bash", Variables.playonlinux_env + "/bash/run_app", 
                            script, winpath(script, path)])
        except (OSError, subprocess.SubprocessError) as e:
            logger.error(f"Failed to run application script: {script}, error: {e}")
            # Try fallback execution - this suggests there may be environment issues
            try:
                subprocess.Popen(["bash", Variables.playonlinux_env + "/bash/run_app", 
                                script, winpath(script, path)])
            except (OSError, subprocess.SubprocessError) as fallback_e:
                raise WineError(
                    f"Failed to execute application script after retry",
                    details=f"Script: {script}, Original error: {e}, Fallback error: {fallback_e}"
                )

def GetWineVersion(game: str) -> str:
    """
    Get the Wine version used by a specific game/application.
    
    This function parses the shortcut file to determine which Wine version
    is configured for a particular application.
    
    Args:
        game: Name of the game/application
        
    Returns:
        Wine version string, or "System" if using system Wine
        
    Note: Uses manual string parsing which is fragile. Consider using
    a proper configuration parser.
    
    TODO: Add error handling for missing or malformed shortcut files
    TODO: Use pathlib for path operations
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except FileNotFoundError:
        return "System"
    
    line = ""
    for ligne in fichier:
        ligne = ligne.replace("\n", "")
        if "PATH=" in ligne and "WineVersions" in ligne:
            line = ligne.replace("//", "/")
            break
    
    if line == "":
        version = "System"
    else:
        version = (line.replace("PATH=", "")
                      .replace("\"", "")
                      .replace(Variables.playonlinux_rep, "")
                      .replace("//", "/"))
        version_parts = version.split("/")
        if len(version_parts) > 1:
            version = version_parts[1]
        else:
            version = "System"
    
    return version

def GetSettings(setting: str, prefix: str = '_POL_') -> str:
    """
    Retrieve a setting value from configuration files.
    
    This function reads configuration files in a simple key=value format
    to retrieve application or prefix-specific settings.
    
    Args:
        setting: The setting key to retrieve
        prefix: Configuration scope ('_POL_' for global, '_EXT_' for extensions,
               or prefix name for Wine prefix-specific settings)
               
    Returns:
        Setting value as string, empty string if not found
        
    Note: This implements a custom configuration format instead of using
    standard Python configuration libraries like configparser.
    
    TODO: Consider migrating to configparser or JSON for better reliability
    TODO: Add proper error handling for file access issues
    """
    pol_root = Path(Variables.playonlinux_rep)
    
    if prefix == "_POL_":
        cfile = pol_root / "playonlinux.cfg"
    elif prefix == "_EXT_":
        cfile = pol_root / "extensions.cfg"
    else:
        cfile = pol_root / "wineprefix" / prefix / "playonlinux.cfg"

    try:
        with cfile.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return ""

    for ligne in fichier:
        ligne = ligne.replace("\n", "")
        if setting + "=" in ligne:
            try:
                # Split on first '=' and rejoin the rest to handle values with '='
                parts = ligne.split("=", 1)
                if len(parts) > 1:
                    return parts[1]
            except (IndexError, ValueError):
                pass
    
    return ""

def SetSettings(setting: str, value: str, prefix: str = '_POL_') -> None:
    """
    Set a configuration setting value.
    
    This function updates or creates a setting in the appropriate configuration file.
    If the setting exists, it's updated; if not, it's appended to the file.
    
    Args:
        setting: The setting key to set
        value: The value to assign
        prefix: Configuration scope ('_POL_' for global, '_EXT_' for extensions,
               or prefix name for Wine prefix-specific settings)
               
    Note: This function has inconsistent error handling and could lose data
    if file operations fail. Consider using atomic writes.
    
    TODO: Add proper error handling and atomic file operations
    TODO: Add backup mechanism for configuration files
    """
    pol_root = Path(Variables.playonlinux_rep)
    
    if prefix == "_POL_":
        cfile = pol_root / "playonlinux.cfg"
    elif prefix == "_EXT_":
        cfile = pol_root / "extensions.cfg"
    else:
        cfile = pol_root / "wineprefix" / prefix / "playonlinux.cfg"

    lines = []
    found = False
    
    # Read existing file if it exists
    try:
        with cfile.open("r") as f:
            lines = [line.replace("\n", "") for line in f.readlines()]
    except (FileNotFoundError, IOError):
        pass  # File doesn't exist, start with empty list
    
    # Update existing setting or mark for addition
    for i, line in enumerate(lines):
        if setting + "=" in line:
            lines[i] = setting + "=" + value
            found = True
            break
    
    # Add new setting if not found
    if not found:
        lines.append(setting + "=" + value)
    
    # Write back to file
    try:
        with cfile.open("w") as f:
            for line in lines:
                f.write(line + "\n")
    except IOError:
        # TODO: Add proper error handling/logging here
        pass

def DeleteSettings(setting: str, prefix: str = '_POL_') -> None:
    """
    Delete a configuration setting from the appropriate configuration file.
    
    Args:
        setting: The setting key to delete
        prefix: Configuration scope ('_POL_' for global, '_EXT_' for extensions,
               or prefix name for Wine prefix-specific settings)
               
    Note: This function lacks proper error handling and could lose data
    if file operations fail.
    
    TODO: Add proper error handling for file operations
    TODO: Add backup mechanism before modifying configuration files
    """
    pol_root = Path(Variables.playonlinux_rep)
    
    if prefix == "_POL_":
        cfile = pol_root / "playonlinux.cfg"
    elif prefix == "_EXT_":
        cfile = pol_root / "extensions.cfg"
    else:
        cfile = pol_root / "wineprefix" / prefix / "playonlinux.cfg"

    try:
        with cfile.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return  # File doesn't exist, nothing to delete

    # Filter out lines containing the setting
    lines = []
    for ligne in fichier:
        ligne = ligne.replace("\n", "")
        if setting + "=" not in ligne:
            lines.append(ligne)

    # Write back filtered content
    try:
        with cfile.open("w") as f:
            for line in lines:
                f.write(line + "\n")
    except IOError:
        # TODO: Add proper error handling/logging here
        pass


def getLog(game: str) -> Optional[str]:
    """
    Get the log setting for a specific game from its shortcut file.
    
    Args:
        game: Name of the game to get log setting for
        
    Returns:
        Log setting value if found, None otherwise
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return None

    for line in fichier:
        line = line.replace("\n","")
        if('#POL_Log=' in line):
            line = line.split("=")
            return(line[1])
    return None

def GetDebugState(game: str) -> bool:
    """
    Get the debug state for a specific game.
    
    Args:
        game: Name of the game to check debug state for
        
    Returns:
        True if debugging is enabled, False otherwise
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return True

    for line in fichier:
        line = line.replace("\n","")
        if('export WINEDEBUG=' in line):
            if(line == 'export WINEDEBUG="-all"'):
                return False
            else:
                return True
    return False

def SetDebugState(game: str, prefix: str, state: bool) -> bool:
    """
    Set the debug state for a specific game.
    
    Args:
        game: Name of the game to set debug state for
        prefix: Wine prefix name
        state: True to enable debugging, False to disable
        
    Returns:
        True if successful, False otherwise
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return False

    lines = []
    for line in fichier:
        line = line.replace("\n", "")
        if 'export WINEDEBUG=' in line:
            if state:
                line = f'export WINEDEBUG="{GetSettings("WINEDEBUG", prefix)}"'
            else:
                line = 'export WINEDEBUG="-all"'
        lines.append(line)

    try:
        with shortcut_path.open("w") as f:
            for line in lines:
                f.write(line + "\n")
        return True
    except IOError:
        return False

def keynat(string):
    r'''A natural sort helper function for sort() and sorted()
    without using regular expressions or exceptions.

    >>> items = ('Z', 'a', '10th', '1st', '9')
    >>> sorted(items)
    ['10th', '1st', '9', 'Z', 'a']
    >>> sorted(items, key=keynat)
    ['1st', '9', '10th', 'a', 'Z']

    Borrowed from http://code.activestate.com/recipes/285264/#c6
    by paul clinch.

    License is the PSF Python License, http://www.python.org/psf/license/ (GPL compatible)
    '''
    it = type(1)
    r = []
    for c in string:
        if c.isdigit():
            d = int(c)
            if r and type( r[-1] ) == it:
                r[-1] = r[-1] * 10 + d
            else:
                r.append(d)
        else:
            r.append(c.lower())
    return r

def open_folder(software: str, cmd: str = "xdg-open") -> None:
    """
    Open the application folder for a software in the file manager.
    
    Args:
        software: Name of the software to open folder for
        cmd: Command to use for opening folders (default: "xdg-open")
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / software
    
    try:
        with shortcut_path.open("r") as f:
            read = f.readlines()
    except (FileNotFoundError, IOError):
        return

    if not len(read):
        return

    # Find the directory change line
    for i, line in enumerate(read):
        if "cd \"" in line:
            AppDir = line[4:-2].replace("//", "/")
            if AppDir != "":
                if os.environ["POL_OS"] == "Mac":
                    subprocess.call(["open", AppDir])
                else:
                    subprocess.call([cmd, AppDir])
            break

def open_folder_prefix(software: str) -> None:
    """
    Open the Wine prefix folder for a software in the file manager.
    
    Args:
        software: Name of the software/prefix to open folder for
        
    TODO: Add proper error handling and use pathlib
    """
    prefix_path = Path(os.environ["POL_USER_ROOT"]) / "wineprefix" / software
    if prefix_path.exists():
        if os.environ["POL_OS"] == "Mac":
            subprocess.call(["open", str(prefix_path)])
        else:
            subprocess.call(["xdg-open", str(prefix_path)])

def VersionLower(version1: str, version2: str) -> bool:
    """
    Compare two version strings to determine if version1 is lower than version2.
    
    This function handles version comparison including development versions
    (those with suffixes like -dev, -beta, etc.).
    
    Args:
        version1: First version string to compare
        version2: Second version string to compare
        
    Returns:
        True if version1 is lower than version2, False otherwise
        
    Note: This function uses broad exception handling and complex logic
    that could be simplified using proper version parsing libraries.
    
    TODO: Consider using packaging.version for more robust version comparison
    """
    version1_parts = version1.split("-")
    version2_parts = version2.split("-")

    # Check if versions are development versions
    dev1 = False
    dev2 = False
    
    try:
        if len(version1_parts) > 1 and version1_parts[1] != "":
            dev1 = True
    except (IndexError, AttributeError):
        dev1 = False

    try:
        if len(version2_parts) > 1 and version2_parts[1] != "":
            dev2 = True
    except (IndexError, AttributeError):
        dev2 = False

    # If base versions are the same, development version is considered lower
    if version1_parts[0] == version2_parts[0]:
        if dev1 and not dev2:
            return True
        else:
            return False

    # Parse numeric version components
    version1_nums = [int(digit) for digit in version1_parts[0].split(".") if digit.isnumeric()]
    while len(version1_nums) < 3:
        version1_nums.append(0)

    version2_nums = [int(digit) for digit in version2_parts[0].split(".") if digit.isnumeric()]
    while len(version2_nums) < 3:
        version2_nums.append(0)

    # Compare version components
    if version1_nums[0] < version2_nums[0]:
        return True
    elif version1_nums[0] == version2_nums[0]:
        if version1_nums[1] < version2_nums[1]:
            return True
        elif version1_nums[1] == version2_nums[1]:
            if version1_nums[2] < version2_nums[2]:
                return True
            else:
                return False
        else:
            return False
    else:
        return False

def convertVersionToInt(version): # Code par MulX en Bash, adapte en python par Tinou
    #rajouter pour les vesions de dev -> la version stable peut sortir
    #les personnes qui utilise la version de dev sont quand même informé d'une MAJ
    #ex 3.8.1 < 3.8.2-dev < 3.8.2
    print("Deprecated !")
    if("dev" in version or "beta" in version or "alpha" in version or "rc" in version):
        version = version.split("-")
        version = version[0]
        versionDev = -5
    else:
        versionDev = 0

    version_s = version.split(".")
    # Calculate version components with proper error handling
    try:
        versionP1 = int(version_s[0])**3 * 1000  # More readable: cubed * 1000
    except (IndexError, ValueError, TypeError) as e:
        logger.debug(f"Failed to parse version major component: {e}")
        versionP1 = 0
        
    try:
        versionP2 = int(version_s[1])**2 * 100  # More readable: squared * 100
    except (IndexError, ValueError, TypeError) as e:
        logger.debug(f"Failed to parse version minor component: {e}")
        versionP2 = 0
        
    try:
        versionP3 = int(version_s[2]) * 10
    except (IndexError, ValueError, TypeError) as e:
        logger.debug(f"Failed to parse version patch component: {e}")
        versionP3 = 0
        
    return versionDev + versionP1 + versionP2 + versionP3

def getPrefix(shortcut: str) -> str:
    """
    Get the Wine prefix name from a shortcut file.
    
    Args:
        shortcut: Name of the shortcut file
        
    Returns:
        Prefix name or empty string if not found
    """
    shortcuts_path = Path(os.environ["POL_USER_ROOT"]) / "shortcuts" / shortcut
    
    # Check if it's a directory (not a shortcut file)
    if shortcuts_path.is_dir():
        return ""
    
    try:
        with shortcuts_path.open('r') as f:
            content = f.read()
        
        for line in content.split("\n"):
            if "export WINEPREFIX=" in line:
                # Extract the prefix path from the line
                prefix_path = line.split('"')[1].replace("//", "/")
                prefix_parts = Path(prefix_path).parts
                
                # Look for the prefix name after wineprefix directory
                if os.environ["POL_OS"] == "Mac":
                    if "PlayOnMac" in prefix_parts:
                        index_of_pol = prefix_parts.index("PlayOnMac")
                        if index_of_pol + 2 < len(prefix_parts):
                            return prefix_parts[index_of_pol + 2]
                else:
                    if ".PlayOnLinux" in prefix_parts:
                        index_of_pol = prefix_parts.index(".PlayOnLinux")
                        if index_of_pol + 2 < len(prefix_parts):
                            return prefix_parts[index_of_pol + 2]
                break
    except (FileNotFoundError, IndexError, IOError):
        pass
    
    return ""


def getArgs(shortcut: str) -> str:
    """
    Get command-line arguments from a shortcut file.
    
    Args:
        shortcut: Name of the shortcut file
        
    Returns:
        Command-line arguments or empty string if not found
    """
    shortcuts_path = Path(os.environ["POL_USER_ROOT"]) / "shortcuts" / shortcut
    
    # Check if it's a directory (not a shortcut file)
    if shortcuts_path.is_dir():
        return ""

    try:
        with shortcuts_path.open('r') as f:
            content = f.read()
        
        for line in content.split("\n"):
            if "POL_Arg" in line:
                # Extract arguments from the line
                parts = line.split("=", 1)
                if len(parts) > 1:
                    return parts[1].strip().replace('"', '')
                break
    except (FileNotFoundError, IOError):
        pass
    
    return ""


def Get_versions(arch: str = 'x86') -> List[str]:
    """
    Get list of installed Wine versions for a specific architecture.
    
    Args:
        arch: Architecture to get versions for (default: 'x86')
        
    Returns:
        List of version strings, sorted in reverse order
        
    TODO: Add proper error handling and use pathlib
    """
    wine_path = Path(Variables.playonlinux_rep) / "wine" / f"{Variables.os_name}-{arch}"
    
    try:
        installed_versions = [item.name for item in wine_path.iterdir() if item.is_dir()]
        installed_versions.sort(key=natsort.natsort_keygen())
        installed_versions.reverse()
        
        # Remove 'installed' directory if present
        try:
            installed_versions.remove("installed")
        except ValueError:
            pass
            
        return installed_versions
    except (FileNotFoundError, OSError):
        return []

def Get_Drives() -> List[str]:
    """
    Get list of Wine prefixes (drives).
    
    Returns:
        Sorted list of prefix names
        
    TODO: Add proper error handling and use pathlib
    """
    wineprefix_path = Path(Variables.playonlinux_rep) / "wineprefix"
    
    try:
        pref = [item.name for item in wineprefix_path.iterdir() if item.is_dir()]
        pref.sort()
        return pref
    except (FileNotFoundError, OSError):
        return []


def SetWinePrefix(game: str, prefix: str) -> None:
    """
    Set the Wine prefix for a game shortcut.
    
    Args:
        game: Name of the game
        prefix: Wine prefix name to set
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return

    lines = []
    pol_root = Path(Variables.playonlinux_rep)
    new_prefix_line = f'export WINEPREFIX="{pol_root / "wineprefix" / prefix}"'
    
    for ligne in fichier:
        ligne = ligne.replace("\n", "")
        if "export WINEPREFIX=" not in ligne or "/wineprefix/" not in ligne:
            lines.append(ligne)
        else:
            lines.append(new_prefix_line)

    try:
        with shortcut_path.open("w") as f:
            for line in lines:
                f.write(line + "\n")
    except IOError:
        # TODO: Add proper error handling
        pass


def writeArgs(game: str, args: str) -> None:
    """
    Write command-line arguments to a game shortcut file.
    
    Args:
        game: Name of the game
        args: Command-line arguments to write
        
    TODO: Add proper error handling and use pathlib
    """
    shortcut_path = Path(Variables.playonlinux_rep) / "shortcuts" / game
    
    try:
        with shortcut_path.open("r") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError):
        return

    lines = []
    for ligne in fichier:
        ligne = ligne.replace("\n", "")
        if "POL_Wine " not in ligne:
            lines.append(ligne)
        else:
            # Replace the POL_Wine line with new arguments
            wine_parts = ligne.split()
            if len(wine_parts) >= 2:
                wine_path = wine_parts[0] + " " + wine_parts[1]  # POL_Wine path
                lines.append(f"{wine_path} {args}")

    try:
        with shortcut_path.open("w") as f:
            for line in lines:
                f.write(line + "\n")
    except IOError:
        # TODO: Add proper error handling
        pass


def AvoidDoubleQuote(chaine: str) -> str:
    """
    Escape double quotes in a string for shell safety.
    
    Args:
        chaine: Input string that may contain double quotes
        
    Returns:
        String with double quotes properly escaped
    """
    if not isinstance(chaine, str):
        return str(chaine)
    return chaine.replace('"', '\\"')


def POL_Open(arg: str) -> None:
    """
    Open a file or URL using the system's default application.
    
    Args:
        arg: File path or URL to open
    """
    try:
        if os.environ["POL_OS"] == "Mac":
            subprocess.Popen(["open", arg])
        else:
            subprocess.Popen(["xdg-open", arg])
    except (OSError, subprocess.SubprocessError) as e:
        raise FileOperationError(
            f"Failed to open file or URL: {arg}",
            file_path=arg,
            operation="open",
            details=str(e)
        )

def POL_Error(message: str) -> None:
    """
    Display an error message dialog.
    
    Args:
        message: Error message to display
    """
    wx.MessageBox(message,_("{0} error").format(os.environ["APPLICATION_TITLE"]))
