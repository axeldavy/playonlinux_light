#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
PlayOnLinux Global Variables and Environment Setup

This module handles the initialization of global environment variables and
system-specific configuration for PlayOnLinux/PlayOnMac/PlayOnBSD.

Copyright (C) 2007-2010 PlayOnLinux Team
Copyright (C) 2011 - Quentin PARIS

This module sets up critical environment variables and paths needed for the
PlayOnLinux ecosystem to function properly across different operating systems.

Note: This code was written primarily before 2010 and uses older Python patterns.
Consider modernizing for better maintainability:
- Use pathlib instead of os.path for path manipulation
- Use proper logging instead of print statements
- Use typing for better code documentation
- Consider using dataclasses or Pydantic for configuration management
"""

import os
import random
import sys
import logging
import logging.handlers
from pathlib import Path
from typing import Optional, Dict, Any

import wx
import lib.playonlinux as playonlinux
from lib.dpiFetcher import dpiFetcher


def setup_logging() -> None:
    """
    Configure application-wide logging for PlayOnLinux.
    
    Sets up both file and console logging with appropriate levels and formatting.
    """
    try:
        # Create logs directory if it doesn't exist
        log_dir = Path(playonlinux_rep) / "logs"
        log_dir.mkdir(exist_ok=True)
        
        # Configure root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        
        # Create formatters
        file_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        console_formatter = logging.Formatter(
            '%(levelname)s - %(name)s - %(message)s'
        )
        
        # File handler for all logs
        log_file = log_dir / "playonlinux.log"
        file_handler = logging.handlers.RotatingFileHandler(
            log_file, maxBytes=10*1024*1024, backupCount=5
        )
        file_handler.setLevel(logging.DEBUG)
        file_handler.setFormatter(file_formatter)
        root_logger.addHandler(file_handler)
        
        # Console handler for errors and warnings
        console_handler = logging.StreamHandler(sys.stderr)
        console_handler.setLevel(logging.WARNING)
        console_handler.setFormatter(console_formatter)
        root_logger.addHandler(console_handler)
        
        # Separate error log for critical issues
        error_log = log_dir / "errors.log"
        error_handler = logging.FileHandler(error_log)
        error_handler.setLevel(logging.ERROR)
        error_handler.setFormatter(file_formatter)
        root_logger.addHandler(error_handler)
        
        logging.info("Logging system initialized successfully")
        
    except Exception as e:
        # Fallback to basic logging if setup fails
        logging.basicConfig(
            level=logging.WARNING,
            format='%(levelname)s - %(name)s - %(message)s'
        )
        logging.error(f"Failed to setup advanced logging: {e}")

# Environment validation - ensure POL_OS is defined
# TODO: Consider using proper logging instead of print + os._exit
try:
    os.environ["POL_OS"]
except KeyError:
    print("ERROR ! Please define POL_OS environment var first.")
    os._exit(1)

# Core application variables - shared across all platforms
# TODO: Consider using environment variable validation and type conversion
os.environ["POL_PORT"] = "0"
# Use pathlib for robust path operations
os.environ["PLAYONLINUX"] = str(Path(__file__).resolve().parent.parent.parent)
os.environ["SITE"] = "http://repository.playonlinux.com"
os.environ["VERSION"] = "4.4.3"
os.environ["POL_ID"] = str(random.randint(1, 100000000))
os.environ["GECKO_SITE"] = "http://wine.playonlinux.com/gecko"
os.environ["MONO_SITE"] = "http://wine.playonlinux.com/mono"
homedir: str = os.environ["HOME"]

# Initialize platform-specific variables that will be set based on OS
os_name: str = "unknown"
windows_add_size: int = 0
windows_add_playonmac: int = 0
widget_borders = wx.RAISED_BORDER

# Package management settings
# Debian packagers should switch this to TRUE to disable:
# - update alerts, bug reports, statistics
# - set proper locale directory and use correct msttcorefonts
os.environ["DEBIAN_PACKAGE"] = "TRUE"

# Platform-specific configuration for PlayOnMac
# TODO: Consider refactoring this into a configuration class with platform-specific subclasses
if os.environ["POL_OS"] == "Mac":
    os.environ["PLAYONMAC"] = os.environ["PLAYONLINUX"]
    os.environ["POL_USER_ROOT"] = os.environ["HOME"]+"/Library/PlayOnMac/"
    os.environ["APPLICATION_TITLE"] = "PlayOnMac"
    os.environ["WINE_SITE"] = "https://phoenicis.playonlinux.com/index.php/wine?os=darwin"
    os.environ["POL_DNS"] = "playonmac.com"
    
    # UI configuration variables for macOS
    windows_add_size: int = 20
    windows_add_playonmac: int = 1
    widget_borders = wx.SIMPLE_BORDER
    os_name: str = "darwin"
    
    # SSL certificate path for macOS Python installations
    # TODO: This hardcoded path should be dynamically detected
    ca_file: str = '../../lib/python3.8/certifi/cacert.pem' 
    os.environ["POL_WGET"] = "wget --prefer-family=IPv4 -q --no-check-certificate"

# Platform-specific configuration for PlayOnLinux
# TODO: This section contains complex wxPython version checks that could be simplified
if os.environ["POL_OS"] == "Linux":
    os.environ["POL_USER_ROOT"] = os.environ["HOME"]+"/.PlayOnLinux/"
    os.environ["APPLICATION_TITLE"] = "PlayOnLinux"
    os.environ["POL_DNS"] = "playonlinux.com"
    os.environ["WINE_SITE"] = "https://phoenicis.playonlinux.com/index.php/wine?os=linux"
    
    # UI configuration based on wxPython version
    # TODO: wxPython 3.x is very old (circa 2013), consider removing legacy support
    if playonlinux.VersionLower(wx.VERSION_STRING, "3.0.0"):
        windows_add_size = 0
        windows_add_playonmac = 0
    else:
        # DPI scaling for modern displays - may return float values
        windows_add_size = int(dpiFetcher().fetch_extra_pixel()) + 60
        windows_add_playonmac = 0

    widget_borders = wx.RAISED_BORDER
    os_name = "linux"
    
    # Network configuration with IPv6 detection
    # TODO: This logic could be extracted into a separate network configuration function
    try:
        ipv6_path = Path("/proc/net/if_inet6")
        if not ipv6_path.exists():
            os.environ["POL_WGET"] = "env LD_LIBRARY_PATH=\""+os.environ["LD_LIBRARY_PATH"]+"\" wget -q"
        else:
            os.environ["POL_WGET"] = "env LD_LIBRARY_PATH=\""+os.environ["LD_LIBRARY_PATH"]+"\" wget --prefer-family=IPv4 -q"
    except KeyError:
        # Fallback when LD_LIBRARY_PATH is not set
        ipv6_path = Path("/proc/net/if_inet6")
        if not ipv6_path.exists():
            os.environ["POL_WGET"] = "env LD_LIBRARY_PATH=\"\" wget -q"
        else:
            os.environ["POL_WGET"] = "env LD_LIBRARY_PATH=\"\" wget --prefer-family=IPv4 -q"

# Platform-specific configuration for PlayOnBSD
# TODO: FreeBSD support appears to be less mature than Mac/Linux
if os.environ["POL_OS"] == "FreeBSD":
    os.environ["POL_USER_ROOT"] = os.environ["HOME"]+"/.PlayOnBSD/"
    os.environ["APPLICATION_TITLE"] = "PlayOnBSD"
    os.environ["WINE_SITE"] = "https://phoenicis.playonlinux.com/index.php/wine?os=freebsd"
    os.environ["POL_DNS"] = "playonlinux.com"
    
    # Simplified UI configuration for FreeBSD
    windows_add_size = 0
    windows_add_playonmac = 0
    widget_borders = wx.RAISED_BORDER
    os_name = "freebsd"
    
    # Network configuration for FreeBSD
    ipv6_path = Path("/proc/net/if_inet6")
    if not ipv6_path.exists():
        os.environ["POL_WGET"] = "wget -q"
    else:
        os.environ["POL_WGET"] = "wget --prefer-family=IPv4 -q"


# Additional network tools configuration
os.environ["POL_CURL"] = "curl"

# Architecture detection and AMD64 compatibility
# TODO: MACHTYPE might not be available on all systems, add fallback
archi_parts = os.environ["MACHTYPE"].split("-")
archi: str = archi_parts[0]

if archi == "x86_64":
    os.environ["AMD64_COMPATIBLE"] = "True"
else:
    os.environ["AMD64_COMPATIBLE"] = "False"

# Global environment variables used across the application
# TODO: These could be organized into a configuration class
os.environ["REPERTOIRE"] = os.environ["POL_USER_ROOT"]
os.environ["TITRE"] = os.environ["APPLICATION_TITLE"]
os.environ["WINEPREFIX"] = os.environ["POL_USER_ROOT"]+"/wineprefix/default"
os.environ["OS_NAME"] = os_name

# Wine-specific configuration
# Disable winemenubuilder to prevent desktop integration issues
os.environ["WINEDLLOVERRIDES"] = "winemenubuilder.exe=d"

# Library path initialization - ensure paths exist even if empty
# TODO: Consider using proper path management utilities
try:
    os.environ["DYLD_LIBRARY_PATH"]
except KeyError:
    os.environ["DYLD_LIBRARY_PATH"] = ""

try:
    os.environ["LD_LIBRARY_PATH"]
except KeyError:
    os.environ["LD_LIBRARY_PATH"] = ""


# Platform-specific PATH and library configuration
# TODO: This section has complex platform-specific logic that could benefit from refactoring
if os.environ["POL_OS"] == "Mac":
    # Configure ImageMagick and Wine paths for macOS
    os.environ["MAGICK_HOME"] = os.environ["PLAYONLINUX"]+"/../unix/image_magick/"
    
    # Add Wine, ImageMagick, and tools to PATH
    os.environ["PATH"] = (os.environ["PLAYONLINUX"]+"/../unix/wine/bin:" + 
                         os.environ["PLAYONLINUX"]+"/../unix/image_magick/bin:" + 
                         os.environ["PLAYONLINUX"]+"/../unix/tools/bin/:" + 
                         os.environ["PATH"])

    # Configure library paths for macOS
    os.environ["WRITE_LD"] = os.environ["LD_LIBRARY_PATH"] + ":" + os.environ["PLAYONLINUX"]+"/../unix/wine/lib"
    os.environ["DYLD_FALLBACK_LIBRARY_PATH"] = os.environ["PLAYONLINUX"]+"/../unix/wine/lib"
    os.environ["WRITE_DYLD_FALLBACK_LIBRARY_PATH"] = os.environ["PLAYONLINUX"]+"/../unix/wine/lib"
    
    # FreeType configuration for better font rendering
    # TODO: This setting may need updates for newer macOS versions
    os.environ["FREETYPE_PROPERTIES"] = "truetype:interpreter-version=35"

    os.environ["WRITE_DYLD"] = os.environ["DYLD_LIBRARY_PATH"]
else:
    # Linux/FreeBSD Wine path configuration
    # Debian maintainers sometimes don't include wineserver in standard PATH
    # TODO: This hardcoded path list should be configurable or auto-detected
    wine_paths = [
        '/usr/lib/i386-linux-gnu/wine/bin', 
        '/usr/lib/i386-linux-gnu/wine-unstable/bin',
        '/usr/lib32/wine', 
        '/usr/lib32/wine-unstable',
        '/usr/lib/wine', 
        '/usr/lib/wine-unstable'
    ]
    
    for winepath in wine_paths:
        wineserver_path = Path(winepath) / "wineserver"
        if wineserver_path.exists():
            os.environ["PATH"] += f':{winepath}'
            break

# Store original environment values for restoration
# TODO: Consider using a context manager for environment variable management
os.environ["PATH_ORIGIN"] = os.environ["PATH"]
os.environ["LD_PATH_ORIGIN"] = os.environ["LD_LIBRARY_PATH"]

try:
    os.environ["LD_32_PATH_ORIGIN"] = os.environ["LD_32_LIBRARY_PATH"]
except KeyError:
    os.environ["LD_32_PATH_ORIGIN"] = ""

os.environ["DYLDPATH_ORIGIN"] = os.environ["DYLD_LIBRARY_PATH"]

# Global application variables
# TODO: These could be better organized as a configuration class
playonlinux_env: str = os.environ["PLAYONLINUX"]
playonlinux_rep: str = os.environ["POL_USER_ROOT"]
version: str = os.environ["VERSION"]
current_user: str = os.environ["USER"]

# Network configuration
os.environ["WGETRC"] = os.environ["POL_USER_ROOT"]+"/configurations/wgetrc"

# Proxy configuration based on user settings
# TODO: This proxy logic could be extracted into a separate network configuration module
if playonlinux.GetSettings("PROXY_ENABLED") == "1":
    proxy_url = playonlinux.GetSettings("PROXY_URL")
    if proxy_url != "":
        proxy_port = playonlinux.GetSettings("PROXY_PORT")
        proxy_login = playonlinux.GetSettings("PROXY_LOGIN")
        
        if proxy_login == "":
            http_proxy = f"http://{proxy_url}:{proxy_port}"
        else:
            proxy_password = playonlinux.GetSettings("PROXY_PASSWORD")
            http_proxy = f"http://{proxy_login}:{proxy_password}@{proxy_url}:{proxy_port}"
        
        os.environ["http_proxy"] = http_proxy

# User agent string for web requests
# TODO: Consider making this configurable or adding more detailed version info
userAgent: str = f"PlayOnLinux/{os.environ['VERSION']}"

# Initialize logging system after all variables are set
setup_logging()
