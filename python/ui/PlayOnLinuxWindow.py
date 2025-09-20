import wx, os
from typing import Optional
import lib.Variables as Variables

class PlayOnLinuxWindow(wx.Frame):
    """
    Base window class for PlayOnLinux applications.
    
    This class provides common functionality for all PlayOnLinux windows,
    including icon setup, font configuration, and platform-specific styling.
    """
    
    def __init__(self, parent: Optional[wx.Window], windowId: int, title: Optional[str] = None, 
                 size: Optional[tuple[int, int]] = None, style: int = wx.DEFAULT_FRAME_STYLE) -> None:
        """
        Initialize the PlayOnLinux window.
        
        Args:
            parent: Parent window (can be None for top-level windows)
            windowId: Unique window identifier
            title: Window title text
            size: Window dimensions as (width, height) tuple
            style: Window style flags
        """
        wx.Frame.__init__(self, parent, windowId, title, size = size, style = style)
        self.SetIcon(wx.Icon(Variables.playonlinux_env + "/etc/playonlinux.png", wx.BITMAP_TYPE_ANY))
        self.parent: Optional[wx.Window] = parent

        if os.environ["POL_OS"] == "Mac":
            self.fontText = wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL,False, "", wx.FONTENCODING_DEFAULT)
            self.fontTitle = wx.Font(14, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, "", wx.FONTENCODING_DEFAULT)
        else :
            self.fontText = wx.Font(8, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_NORMAL,False, "", wx.FONTENCODING_DEFAULT)
            self.fontTitle = wx.Font(10, wx.FONTFAMILY_DEFAULT, wx.FONTSTYLE_NORMAL, wx.FONTWEIGHT_BOLD, False, "", wx.FONTENCODING_DEFAULT)
