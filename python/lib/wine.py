#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
Wine Registry and Configuration Management

This module provides utilities for reading and manipulating Wine registry
values and configuration settings for PlayOnLinux Wine prefixes.

Copyright (C) 2007-2010 PlayOnLinux Team

Note: This module uses manual registry file parsing which could be fragile.
Modern alternatives might include:
- Using Wine's built-in registry tools programmatically
- Implementing proper registry parsing with error handling
- Using structured configuration formats instead of raw registry manipulation

TODO: Consider modernizing registry access methods
TODO: Add proper error handling for corrupted registry files
TODO: Add validation for registry value types
"""

from typing import Dict, List, Any, Union
import os
from pathlib import Path

from . import Variables


def LoadRegValues(prefix: str, values: List[str]) -> Dict[str, str]:
    """
    Load registry values from a Wine prefix's user.reg file.
    
    This function parses the user.reg file to extract specific registry
    values for a given Wine prefix.
    
    Args:
        prefix: Name of the Wine prefix to read from
        values: List of registry value names to look for
        
    Returns:
        Dictionary mapping value names to their registry values.
        Missing values are set to "default".
        
    Note: This function uses manual text parsing of registry files which
    is fragile and may not handle all registry formats correctly.
    
    TODO: Replace with proper registry parsing library
    TODO: Add support for different registry value types (REG_DWORD, etc.)
    TODO: Handle registry file encoding issues properly
    TODO: Add validation for malformed registry entries
    
    Example:
        >>> values = LoadRegValues("myprefix", ["SomeKey", "AnotherKey"])
        >>> print(values["SomeKey"])  # Returns value or "default"
    """
    cfile = Path(Variables.playonlinux_rep) / "wineprefix" / prefix / "user.reg"
    result: Dict[str, str] = {}

    # Initialize all requested values to default
    for element in values:
        result[element] = "default"

    try:
        with cfile.open("r", encoding="utf-8", errors="ignore") as f:
            fichier = f.readlines()
    except (FileNotFoundError, IOError, UnicodeDecodeError):
        # Return defaults if file cannot be read
        return result

    # Parse registry file line by line
    for line in fichier:
        line = line.replace("\n", "")
        
        for element in values:
            if element in line:
                # Clean up registry value format
                # Remove quotes and handle Wine bug #37575 (trailing \0)
                line = line.replace("\"", "").rstrip("\\0")
                
                # Split on '=' to get value part
                parts = line.split("=", 1)
                if len(parts) > 1:
                    result[element] = parts[1]
                break

    return result
