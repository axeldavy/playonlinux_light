import os
from typing import Generator


def fetchUserOS() -> str:
    """
    Determine the current operating system.

    Returns:
        Operating system identifier: 'darwin' for Mac, 'linux' for Linux,
        or 'freebsd' for other systems
    """
    if (os.environ["POL_OS"] == "Mac"):
        return "darwin"
    elif (os.environ["POL_OS"] == "Linux"):
        return "linux"
    else:
        return "freebsd"


def architecture_is_supported(architecture_name: str) -> bool:
    """
    Check if a given architecture is supported on the current operating system.

    Args:
        architecture_name: Name of the architecture to check (e.g., 'x86', 'amd64', 'x86on64')

    Returns:
        True if the architecture is supported on the current OS, False otherwise
    """
    if fetchUserOS() == "linux":
        return architecture_name in ["x86", "amd64"]

    if fetchUserOS() == "darwin":
        if int(os.environ.get("OSX_VERSION", 0)) >= 19:
            return architecture_name in ["x86on64", "amd64"]
        else:
            return architecture_name in ["x86", "amd64"]
    return True ## FIXME


def fetch_supported_archs() -> Generator[str, None, None]:
    """
    Get all supported architectures for the current operating system.

    Yields:
        Architecture names that are supported on the current OS
    """
    for available_arch in ["x86", "x86on64", "amd64"]:
        if architecture_is_supported(available_arch):
            yield available_arch
