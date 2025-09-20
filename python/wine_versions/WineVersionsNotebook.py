from collections.abc import Callable
import dearcygui as dcg
import typing

from lib import Variables

from context import POLContext


class WineVersionsNotebook(dcg.ChildWindow):
    """
    A notebook widget for managing Wine versions across different architectures.
    
    This class provides a tabbed interface where each tab represents a different
    architecture (x86, amd64, etc.) and allows users to view available and
    installed Wine versions, and install/uninstall them.
    """

    def __init__(self, context: POLContext, **kwargs) -> None:
        """
        Initialize the Wine Versions notebook.
        """
        kwargs.setdefault("width", "fillx")
        kwargs.setdefault("height", "filly")
        kwargs.setdefault('no_scrollbar', True)

        super().__init__(context, **kwargs)

        # Load images for icons
        self._wine_package_texture: dcg.Texture = context.load_image_texture(
            Variables.playonlinux_env + "/etc/install/wine-packages.png"
        )
        self._wine_in_use_texture: dcg.Texture = context.load_image_texture(
            Variables.playonlinux_env + "/etc/install/wine-in-use.png"
        )
        self._image_onglet_texture: dcg.Texture = context.load_image_texture(
            Variables.playonlinux_env + "/etc/onglet/wine.png"
        )

        self._tab_bar = dcg.TabBar(context, parent=self, width="fillx", height="filly")
        self._available_wine_versions_selectors: dict[str, dcg.VerticalLayout] = {}
        self._installed_wine_versions_selectors: dict[str, dcg.VerticalLayout] = {}
        self._button_uninstall: dict[str, dcg.Button] = {}
        self._button_install: dict[str, dcg.Button] = {}
        self._panels: dict[str, dcg.Tab] = {}

        self.on_install_handler: Callable[[str, str], None] | None = None
        self.on_remove_handler: Callable[[str, str], None] | None = None

    def add_architecture_tab(self, arch: str = "x86") -> None:
        """
        Add a new tab for managing Wine versions of a specific architecture.
        
        Args:
            arch: Architecture name (defaults to 'x86')
        """
        with self._tab_bar:
            with dcg.Tab(self.context, label=_("Wine versions") + " (" + arch + ")") as panel:
                with dcg.HorizontalLayout(self.context, no_wrap=True, alignment_mode=dcg.Alignment.JUSTIFIED, width="fullx", height="filly"):
                    with dcg.ChildWindow(self.context, width="0.4*fullx", height="filly", border=False, no_scroll_with_mouse=True, no_scrollbar=True):
                        dcg.Text(self.context, value=_("Available Wine versions:"))
                        with dcg.ChildWindow(self.context, width="fillx", height="filly"):
                            self._available_wine_versions_selectors[arch] = dcg.VerticalLayout(self.context)
                    with dcg.HorizontalLayout(self.context, alignment_mode=dcg.Alignment.CENTER, width="0.2*fullx", height="filly"):
                        self._button_install[arch] = dcg.Button(self.context, label=">", enabled=False, callback=lambda s, t: self._on_install(arch))
                        self._button_uninstall[arch] = dcg.Button(self.context, label="<", enabled=False, callback=lambda s, t: self._on_delete(arch))
                    with dcg.ChildWindow(self.context, width="0.4*fullx", height="filly", border=False, no_scroll_with_mouse=True, no_scrollbar=True):
                        dcg.Text(self.context, value=_("Installed Wine versions:"))
                        with dcg.ChildWindow(self.context, width="fillx", height="filly"):
                            self._installed_wine_versions_selectors[arch] = dcg.VerticalLayout(self.context)

            self._panels[arch] = panel


    def clean_version_of_architecture(self, arch: str) -> None:
        """
        Clear all version entries for a specific architecture.
        
        Args:
            arch: Architecture to clean
        """
        self._available_wine_versions_selectors[arch].children = []
        self._installed_wine_versions_selectors[arch].children = []
        self._button_install[arch].enabled = False
        self._button_uninstall[arch].enabled = False

    def add_available_version(self, arch: str, version: str) -> None:
        """
        Add an available Wine version to the list for a specific architecture.
        
        Args:
            arch: Target architecture
            version: Wine version name to add
        """
        with self._available_wine_versions_selectors[arch]:
            dcg.Selectable(self.context, label=version, user_data=arch, callback=lambda s, t: self._on_select_available_wine_version(t))

    def add_installed_version(self, arch: str, version: str) -> None:
        """
        Add an installed Wine version to the list for a specific architecture.
        
        Args:
            arch: Target architecture
            version: Wine version name to add
        """
        with self._installed_wine_versions_selectors[arch]:
            dcg.Selectable(self.context, label=version, user_data=arch, callback=lambda s, t: self._on_select_installed_wine_version(t))

    def _on_select_installed_wine_version(self, item: dcg.baseItem) -> None:
        """
        Handle selection of an installed Wine version.
        
        Args:
            item: The selected item
        """
        selectable: dcg.Selectable = typing.cast(dcg.Selectable, item)
        architecture: str = typing.cast(str, selectable.user_data)
        version: str = selectable.label
        # Unselect the other versions
        for selectable_item in self._installed_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable) and selectable_item.label != version:
                selectable_item.value = False
        for selectable_item in self._available_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable):
                selectable_item.value = False

        self._button_uninstall[architecture].enabled = True
        self._button_install[architecture].enabled = False

    def _on_select_available_wine_version(self, item: dcg.baseItem) -> None:
        """
        Handle selection of an available Wine version.
        
        Args:
            item: The selected item
        """
        selectable: dcg.Selectable = typing.cast(dcg.Selectable, item)
        architecture: str = typing.cast(str, selectable.user_data)
        version: str = selectable.label
        # Unselect the other versions
        for selectable_item in self._available_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable) and selectable_item.label != version:
                selectable_item.value = False
        for selectable_item in self._installed_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable):
                selectable_item.value = False

        self._button_install[architecture].enabled = True
        self._button_uninstall[architecture].enabled = False

    def _on_install(self, architecture: str) -> None:
        """
        Handle install button click for a specific architecture.
        
        Args:
            architecture: Architecture for which to install the selected version
        """
        for selectable_item in self._available_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable) and selectable_item.value:
                version = selectable_item.label
                if self.on_install_handler is not None:
                    self.on_install_handler(architecture, version)
                break

    def _on_delete(self, architecture: str) -> None:
        """
        Handle uninstall button click for a specific architecture.
        
        Args:
            architecture: Architecture for which to uninstall the selected version
        """
        for selectable_item in self._installed_wine_versions_selectors[architecture].children:
            if isinstance(selectable_item, dcg.Selectable) and selectable_item.value:
                version = selectable_item.label
                if self.on_remove_handler is not None:
                    self.on_remove_handler(architecture, version)
                break
