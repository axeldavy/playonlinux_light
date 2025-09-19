import threading, time, os
from typing import Optional
from pathlib import Path

import requests

import lib.Variables as Variables

class DescriptionFetcher(threading.Thread):
    """
    Asynchronous fetcher for game descriptions and images using modern HTTP client.
    
    This class handles downloading game information, screenshots, and ratings
    from PlayOnLinux servers using requests library for robust networking.
    """
    
    def __init__(self) -> None:
        threading.Thread.__init__(self)
        self.getDescription = ""
        self.getDescription_bis = ""
        self.htmlContent = ""
        self.htmlwait = "###WAIT###"
        self.stars = "0"
        self.cat = 0
        self.thread_running = False
        self.start()
        
        # Initialize paths using pathlib
        self.med_miniature: Optional[str] = None
        default_miniature = Path(Variables.playonlinux_env) / "resources" / "images" / "pol_min.png"
        self.miniature = str(default_miniature)
        self.miniature_defaut = str(default_miniature)
        
        # Configure requests session
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': getattr(Variables, 'userAgent', 'PlayOnLinux')
        })
        self.timeout = 10  # Default timeout for requests

    def download(self, game: str) -> None:
        """Request download of game description and images."""
        self.getDescription = game

    def _download_file(self, url: str, file_path: Path) -> bool:
        """
        Download a file from URL to local path with error handling.
        
        Args:
            url: URL to download from
            file_path: Local path to save file
            
        Returns:
            True if download successful, False otherwise
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            
            # Ensure parent directory exists
            file_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Write content based on response type
            if response.headers.get('content-type', '').startswith('image/'):
                # Binary content for images
                with file_path.open('wb') as f:
                    f.write(response.content)
            else:
                # Text content for other files
                with file_path.open('w', encoding='utf-8') as f:
                    f.write(response.text)
            return True
            
        except (requests.exceptions.RequestException, IOError):
            return False

    def _get_text_content(self, url: str) -> str:
        """
        Get text content from URL with error handling.
        
        Args:
            url: URL to fetch content from
            
        Returns:
            Text content or empty string if failed
        """
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.text.strip()
        except requests.exceptions.RequestException:
            return ""

    def run(self) -> None:
        """Main thread loop for fetching game information."""
        self.thread_running = True
        
        while self.thread_running:
            if not self.getDescription:
                time.sleep(0.1)
                continue
                
            # Initialize content
            self.htmlContent = self.htmlwait
            time.sleep(0.5)
            self.getDescription_bis = self.getDescription
            self.med_miniature = None
            
            # Parse description request
            cut = self.getDescription.split(":")
            if cut[0] == "get":
                # Non-validated script warning
                self.miniature = self.miniature_defaut
                self.htmlContent = (
                    "<font color=red><b>WARNING !</b><br />"
                    "You are going to execute a non-validated script. <br />"
                    "This functionality has been added to make script testing easier.<br />"
                    "It can be dangerous for your computer. <br />"
                    "PlayOnLinux will NOT be responsible for any damages.</font>"
                )
                self.stars = "0"
            else:
                # Fetch game information from servers
                self._fetch_game_info()
            
            # Mark request as processed
            if self.getDescription == self.getDescription_bis:
                self.getDescription = ""

    def _fetch_game_info(self) -> None:
        """
        Fetch comprehensive game information including screenshots, description, and rating.
        """
        game_name = self.getDescription.replace(" ", "%20")
        tmp_path = Path(Variables.playonlinux_rep) / "tmp"
        
        # Fetch screenshot information
        screenshot_id = self._get_text_content(
            f"{os.environ['SITE']}/V4_data/repository/screenshot.php?id={game_name}"
        )
        
        # Download miniature/screenshot
        if screenshot_id and screenshot_id != "0":
            # Download V4 miniature
            min_url = f'http://www.playonlinux.com/images/apps/min/{screenshot_id}'
            min_path = tmp_path / f"min{screenshot_id}"
            
            if self._download_file(min_url, min_path):
                self.miniature = str(min_path)
                
                # Also try to download medium size image
                med_url = f'http://www.playonlinux.com/images/apps/med/{screenshot_id}'
                med_path = tmp_path / f"med{screenshot_id}"
                
                if self._download_file(med_url, med_path):
                    self.med_miniature = str(med_path)
            else:
                self._fallback_miniature(game_name, tmp_path)
        else:
            self._fallback_miniature(game_name, tmp_path)
        
        # Fetch description
        desc_url = f"{os.environ['SITE']}/V4_data/repository/get_description.php?id={game_name}"
        description = self._get_text_content(desc_url)
        
        if description and "<i>No description</i>" not in description:
            self.htmlContent = description
        else:
            # Fallback for missing description - would need internationalization
            self.htmlContent = "<i>No description available</i>"
        
        # Add beta warning if needed
        if self.cat == 12:
            self.htmlContent += (
                "<br /><br /><font color=red><b>WARNING !</b><br />"
                "You are going to execute a beta script. <br />"
                "This functionality has been added to make script testing easier.<br />"
                "It might not work as expected.</font>"
            )
        
        # Fetch rating
        stars_url = f"{os.environ['SITE']}/V4_data/repository/stars.php?n={game_name}"
        self.stars = self._get_text_content(stars_url) or "0"

    def _fallback_miniature(self, game_name: str, tmp_path: Path) -> None:
        """
        Try to fetch V2 miniature as fallback.
        
        Args:
            game_name: URL-encoded game name
            tmp_path: Temporary directory path
        """
        try:
            v2_url = f"{os.environ['SITE']}/V2_data/miniatures/{game_name}"
            min_path = tmp_path / "min"
            
            if self._download_file(v2_url, min_path):
                self.miniature = str(min_path)
            else:
                self.miniature = self.miniature_defaut
        except Exception:
            self.miniature = self.miniature_defaut
