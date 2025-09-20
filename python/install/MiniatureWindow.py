import wx

import lib.Variables as Variables

class MiniatureWindow(wx.Frame):
    """
    Window for displaying enlarged application screenshots/miniatures.
    
    This window shows a larger version of application screenshots when
    the user clicks on the miniature in the installation window.
    """
    
    def __init__(self, parent: wx.Window | None, id: int, title: str, img: str) -> None:
        """
        Initialize the miniature display window.
        
        Args:
            parent: Parent window
            id: Window identifier
            title: Window title (typically application name)
            img: Path to the image file to display
        """
        wx.Frame.__init__(self, parent, -1, title, size = (800, 600+Variables.windows_add_size))
        self.SetIcon(wx.Icon(Variables.playonlinux_env+"/etc/playonlinux.png", wx.BITMAP_TYPE_ANY))
        self.img: wx.StaticBitmap = wx.StaticBitmap(self, -1, wx.Bitmap(img))
