#!/usr/bin/python3
# -*- coding: utf-8 -*-

# Copyright (C) 2008 Pâris Quentin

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

# PlayOnLinux wrapper
encoding = 'utf-8'

import os, time, sys, subprocess, signal
from typing import Any, Optional

try :
    os.environ["POL_OS"]
except :
    print("ERROR ! Please define POL_OS environment var first.")
    os._exit(1)

import wx
import lib.lng as lng
import lib.Variables as Variables
import threading, debug
from setupwindow import gui_server


class MainWindow(wx.Frame):
    """
    Main wrapper window for PlayOnLinux setup processes.
    
    This window manages setup windows, process registration, and communication
    between the GUI server and setup scripts. It remains hidden and acts as
    a coordinator for the setup process.
    """
    
    def __init__(self, parent: Optional[wx.Window], id: int, title: str) -> None:
        """
        Initialize the main wrapper window.
        
        Args:
            parent: Parent window (typically None)
            id: Window identifier
            title: Window title
        """
        wx.Frame.__init__(self, parent, 1000, title, size = (0,0), style=wx.NO_BORDER|wx.WS_EX_BLOCK_EVENTS|wx.FRAME_NO_TASKBAR|wx.FRAME_SHAPED) # I know, that's not clean at all
        self.windowList: dict[str, Any] = {}
        self.registeredPid: list[int] = []
        self.myScript: Optional['Program'] = None

        # Manage updater
        # SetupWindow timer. The server is in another thread and GUI must be run from the main thread
        self.SetupWindowTimer: wx.Timer = wx.Timer(self, 1)
        self.Bind(wx.EVT_TIMER, self.SetupWindowAction, self.SetupWindowTimer)
        self.SetupWindowTimer_action: Optional[list[str]] = None
        self.SetupWindowTimer.Start(10)
        self.SetupWindowTimer_delay: int = 10
        self.windowOpened: int = 0

    def SetupWindowTimer_SendToGui(self, recvData: str) -> None:
        """
        Send data from the GUI server to the main thread for processing.
        
        Args:
            recvData: Tab-separated data received from the setup script
        """
        recvData = recvData.split("\t")
        while(self.SetupWindowTimer_action != None):
            time.sleep(0.1)
        self.SetupWindowTimer_action = recvData
        
    def SetupWindowAction(self, event: wx.TimerEvent) -> Optional[bool]:
        """
        Process setup window actions on timer events.
        
        Args:
            event: Timer event that triggered this method
            
        Returns:
            Result from action processing, or None
        """
        if(self.SetupWindowTimer_action != None):
            return gui_server.readAction(self)
        if(self.myScript.programrunning == False):
            self.POLDie()

    def BugReport(self, event: wx.Event) -> None:
        """
        Show or create the debug/bug report window.
        
        Args:
            event: Event that triggered the bug report
        """
        try:
            self.debugFrame.Show()
            self.debugFrame.SetFocus()
        except:
            self.debugFrame = debug.MainWindow(None, -1, _("{0} debugger").format(os.environ["APPLICATION_TITLE"]))
            self.debugFrame.Center(wx.BOTH)
            self.debugFrame.Show()

    def POLDie(self) -> None:
        """
        Clean shutdown of all registered processes and the application.
        
        Kills all registered child processes and exits the application.
        """
        for pid in self.registeredPid:
            try:
                os.kill(-pid, signal.SIGKILL)
            except OSError:
                pass
            try:
                os.kill(pid, signal.SIGKILL)
            except OSError:
                pass
        app.POLServer.closeServer()
        os._exit(0)

    def POLRestart(self) -> bool:
        """
        Handle application restart request.
        
        Returns:
            False (restart not implemented)
        """
        return False

    def ForceClose(self, signal: int, frame: Any) -> None:
        """
        Handle forced closure via signal (e.g., Ctrl+C).
        
        Args:
            signal: Signal number that triggered the close
            frame: Current stack frame
        """
        print("\nCtrl+C pressed. Killing all processes...")
        self.POLDie()

    def Destroy(self) -> bool:
        """
        Clean up resources when destroying the window.
        
        Returns:
            True if window was successfully destroyed
        """
        self.SetupWindowTimer.Stop()
        return super().Destroy()

   
class Program(threading.Thread):
    """
    Thread class for running setup scripts.
    
    This class manages the execution of bash setup scripts in a separate
    thread, monitoring their execution status and handling process lifecycle.
    """
    
    def __init__(self) -> None:
        """Initialize and start the program thread."""
        threading.Thread.__init__(self)
        self.start()
        self.programrunning: bool = True

    def run(self) -> None:
        """
        Main thread execution method.
        
        Executes the setup script specified in command line arguments
        and monitors its execution status.
        """
        self.running: bool = True
        self.chaine: str = ""
        print("Script started "+sys.argv[1])
        for arg in sys.argv[2:]:
                self.chaine+=" \""+arg+"\""
        self.proc: subprocess.Popen[bytes] = subprocess.Popen("bash \""+sys.argv[1]+"\""+self.chaine, shell=True)
        while(self.running == True):
                self.proc.poll()
                if(self.proc.returncode != None):
                    self.programrunning = False
                time.sleep(1)

class PlayOnLinuxApp(wx.App):
    """
    Main PlayOnLinux application class.
    
    This class initializes the application, sets up the GUI server,
    and manages the overall application lifecycle.
    """
    
    def OnInit(self) -> bool:
        """
        Initialize the PlayOnLinux application.
        
        Sets up the main window, GUI server, and starts the setup script.
        
        Returns:
            True if initialization was successful
        """
        lng.iLang()

        subprocess.call(["bash", Variables.playonlinux_env+"/bash/startup"])

        self.frame: MainWindow = MainWindow(None, -1, os.environ["APPLICATION_TITLE"])
        # Gui Server
        self.POLServer: gui_server.gui_server = gui_server.gui_server(self.frame)
        self.POLServer.start()
        
        i: int = 0
        while(os.environ["POL_PORT"] == "0"):
            time.sleep(0.01)
            if(i >= 300):
                 wx.MessageBox(_("{0} is not able to start POL_SetupWindow_server.").format(os.environ["APPLICATION_TITLE"]),_("Error"))
                 os._exit(0)
                 break
            i+=1 
        self.frame.myScript = Program()
   
        self.SetTopWindow(self.frame)
        self.frame.Show(True)
        self.frame.Hide()
        return True
  

lng.Lang()

app: PlayOnLinuxApp = PlayOnLinuxApp(redirect=False)
app.MainLoop()
