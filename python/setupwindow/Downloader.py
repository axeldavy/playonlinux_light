import threading
from typing import Optional, Callable
from pathlib import Path

import requests


class Downloader(threading.Thread):
    """
    Modern HTTP downloader with progress tracking and robust error handling.
    
    This class provides asynchronous file downloading using requests library
    with proper progress reporting and comprehensive error handling.
    """
    
    def __init__(self, url: str, local: str) -> None:
        threading.Thread.__init__(self)
        self.url = url
        self.local = local
        self.taille_fichier = 0  # Total file size
        self.taille_bloc = 8192  # Block size for downloading
        self.nb_blocs = 0  # Number of blocks downloaded
        self.finished = False
        self.failed = False
        self.error_message = ""
        
        # Configure session with timeouts and retries
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'PlayOnLinux/4.0 (compatible; requests)'
        })
        
        self.start()

    def onHook(self, nb_blocs: int, taille_bloc: int, taille_fichier: int) -> None:
        """
        Progress callback for download monitoring.
        
        Args:
            nb_blocs: Number of blocks downloaded
            taille_bloc: Size of each block
            taille_fichier: Total file size
        """
        self.nb_blocs = nb_blocs
        self.taille_bloc = taille_bloc
        self.taille_fichier = taille_fichier

    def download(self) -> None:
        """
        Download file with progress tracking and error handling.
        """
        try:
            # Create parent directories if needed
            local_path = Path(self.local)
            local_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Start download with streaming to handle large files
            response = self.session.get(
                self.url, 
                stream=True, 
                timeout=(10, 30)  # (connect_timeout, read_timeout)
            )
            response.raise_for_status()
            
            # Get file size from headers
            self.taille_fichier = int(response.headers.get('content-length', 0))
            
            # Download with progress tracking
            downloaded = 0
            with local_path.open('wb') as f:
                for chunk in response.iter_content(chunk_size=self.taille_bloc):
                    if chunk:  # Filter out keep-alive chunks
                        f.write(chunk)
                        downloaded += len(chunk)
                        
                        # Update progress
                        if self.taille_fichier > 0:
                            self.nb_blocs = downloaded // self.taille_bloc
                            # Call progress hook if it exists
                            self.onHook(self.nb_blocs, self.taille_bloc, self.taille_fichier)
                        
        except requests.exceptions.Timeout:
            self.failed = True
            self.error_message = "Download timeout"
        except requests.exceptions.ConnectionError:
            self.failed = True
            self.error_message = "Connection error"
        except requests.exceptions.HTTPError as e:
            self.failed = True
            self.error_message = f"HTTP error: {e.response.status_code}"
        except requests.exceptions.RequestException as e:
            self.failed = True
            self.error_message = f"Request error: {str(e)}"
        except IOError as e:
            self.failed = True
            self.error_message = f"File I/O error: {str(e)}"
        except Exception as e:
            self.failed = True
            self.error_message = f"Unexpected error: {str(e)}"
        finally:
            self.finished = True

    def run(self) -> None:
        """Main thread method."""
        self.download()

    def get_progress(self) -> float:
        """
        Get download progress as percentage.
        
        Returns:
            Progress as float between 0.0 and 100.0
        """
        if self.taille_fichier > 0:
            downloaded = self.nb_blocs * self.taille_bloc
            return min(100.0, (downloaded / self.taille_fichier) * 100.0)
        return 0.0
