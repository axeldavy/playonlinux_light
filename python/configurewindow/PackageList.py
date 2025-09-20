from lib import Variables


class PackageList:
    """
    Manages the list of available PlayOnLinux packages/components.

    This class handles loading, parsing, and querying the list of available
    Wine components and packages that can be installed in virtual drives.
    """

    def __init__(self) -> None:
        """Initialize the package list and load available packages."""
        self.available_packages: str = ""
        self.loadList()

    def loadList(self) -> None:
        """Load the package list from the POL_Functions file."""
        try:
            self.available_packages = open(Variables.playonlinux_rep + "/configurations/listes/POL_Functions",
                                           "r").read()
        except IOError as e:  # File does not exits  it will be created when pol is updated
            pass

    def getList(self) -> str:
        """
        Get the raw package list content.

        Returns:
            Raw content of the package list file
        """
        return self.available_packages

    def getCutList(self) -> list[str]:
        """
        Get a filtered list of package lines containing 'POL_Install'.

        Returns:
            List of package lines that contain POL_Install functions
        """
        clist = self.available_packages.split("\n")
        flist = []
        for key in clist:
            if ("POL_Install" in key):
                flist.append(key)
        return flist

    def getParsedList(self) -> list[str]:
        """
        Get a list of human-readable package names.

        Returns:
            List of package display names extracted from the package lines
        """
        clist = self.getCutList()
        flist = []
        for key in clist:
            flist.append(PackageList.getNameFromPackageLine(key))
        return flist

    def getNameFromId(self, id: int) -> str:
        """
        Get package name by its index in the parsed list.

        Args:
            id: Index of the package in the list

        Returns:
            Package name at the specified index
        """
        return self.getParsedList()[id]

    def getPackageFromName(self, selectedPackage: str) -> str:
        """
        Get the actual package function name from a display name.

        Args:
            selectedPackage: Display name of the package

        Returns:
            Internal package function name (e.g., POL_Install_packagename)
        """
        broken = False
        for key in self.getCutList():
            key_split = key.split(":")
            try:
                if (key_split[1] == selectedPackage):  # We found it
                    selectedPackage = key_split[0]
                    broken = True
                    break

            except IndexError as e:  # Index error : There is no ':' in the line, so the content of the line is the package we want to install. No need to continue
                broken = True
                break

        if (broken == False):
            selectedPackage = "POL_Install_" + selectedPackage
        return selectedPackage

    @staticmethod
    def getNameFromPackageLine(package: str) -> str:
        """
        Extract the display name from a package line.

        Args:
            package: Package line from the configuration file

        Returns:
            Human-readable package name
        """
        try:
            realName = package.split(":")[1].replace("POL_Install_", "")
        except IndexError as e:
            realName = package.replace("POL_Install_", "")
        return realName
