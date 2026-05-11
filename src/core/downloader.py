import os
import threading
import time
import logging
import requests
from typing import Optional, Dict, Any, Callable
from dataclasses import dataclass
import yt_dlp

logger = logging.getLogger(__name__)

@dataclass
class DownloadProgress:
    filename: str
    progress: float
    speed: str = ""
    eta: str = ""
    status: str = "downloading"

class DownloadEngine:
    def __init__(self, download_path: str = None):
        self.download_path = download_path or os.path.join(os.path.expanduser("~"), "Downloads")
        os.makedirs(self.download_path, exist_ok=True)
        self.active_downloads = {}

    def download(self, url: str, options: Dict = None, progress_callback: Callable = None, filename: str = None):
        def run():
            try:
                if filename:
                    outtmpl = os.path.join(self.download_path, filename)
                else:
                    outtmpl = os.path.join(self.download_path, '%(title)s.%(ext)s')
                ydl_opts = {
                    'format': 'best[height<=720]',  # أقل جودة لسرعة أكبر
                    'outtmpl': outtmpl,
                    'progress_hooks': [lambda d: self._hook(d, progress_callback)],
                    'concurrent_fragment_downloads': 16,  # تحميل متزامن للfragments
                    'fragment_retries': 10,
                    'skip_unavailable_fragments': True,
                    'no_part': True,  # تجنب ملفات .part مؤقتة
                    'ffmpeg_location': os.path.join(os.path.dirname(__file__), '..', '..', 'myvenv', 'Scripts', 'ffmpeg.exe') if os.name == 'nt' else None,
                }
                if options: ydl_opts.update(options)
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    ydl.download([url])
            except Exception as e:
                logger.error(f"Download error: {e}")
                raise

    def download_sync(self, url: str, options: Dict = None, progress_callback: Callable = None, filename: str = None):
        try:
            if filename and filename.strip().lower() not in ('unknown', 'untitled', 'untitled.m4a', 'unknown.mp3', 'unknown.m4a'):
                outtmpl = os.path.join(self.download_path, filename)
            else:
                outtmpl = os.path.join(self.download_path, '%(title)s.%(ext)s')
            ydl_opts = {
                'format': 'best',
                'outtmpl': outtmpl,
                'progress_hooks': [lambda d: self._hook(d, progress_callback)],
                'concurrent_fragment_downloads': 16,
                'fragment_retries': 10,
                'skip_unavailable_fragments': True,
                'no_part': True,
                'ffmpeg_location': os.path.join(os.path.dirname(__file__), '..', '..', 'myvenv', 'Scripts', 'ffmpeg.exe') if os.name == 'nt' else None,
            }
            if options: ydl_opts.update(options)
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                ydl.download([url])
            return outtmpl
        except Exception as e:
            logger.error(f"Download error: {e}")
            raise

    def download_file(self, url: str, filename: str = None, progress_callback: Callable = None):
        def run():
            if not filename:
                filename = os.path.basename(url.split('?')[0]) or 'downloaded_file'
            try:
                response = requests.get(url, stream=True)
                response.raise_for_status()
                total_size = int(response.headers.get('content-length', 0))

                filepath = os.path.join(self.download_path, filename)

                with open(filepath, 'wb') as f:
                    downloaded = 0
                    for chunk in response.iter_content(chunk_size=8192):
                        if chunk:
                            f.write(chunk)
                            downloaded += len(chunk)
                            if progress_callback and total_size:
                                progress = (downloaded / total_size) * 100
                                progress_callback(DownloadProgress(filename, progress))
                if progress_callback:
                    progress_callback(DownloadProgress(filename, 100, status='completed'))
            except Exception as e:
                logger.error(f"File download error: {e}")
                if progress_callback:
                    progress_callback(DownloadProgress(filename or 'file', 0, status='failed'))

        thread = threading.Thread(target=run)
        thread.start()
        return thread

    def download_file_sync(self, url: str, filename: str = None, progress_callback: Callable = None):
        try:
            response = requests.get(url, stream=True)
            response.raise_for_status()
            total_size = int(response.headers.get('content-length', 0))

            if not filename:
                filename = os.path.basename(url) or 'downloaded_file'
            filepath = os.path.join(self.download_path, filename)

            with open(filepath, 'wb') as f:
                downloaded = 0
                for chunk in response.iter_content(chunk_size=8192):
                    if chunk:
                        f.write(chunk)
                        downloaded += len(chunk)
                        if progress_callback and total_size:
                            progress = (downloaded / total_size) * 100
                            progress_callback(DownloadProgress(filename, progress))
            if progress_callback:
                progress_callback(DownloadProgress(filename, 100, status='completed'))
            return filepath
        except Exception as e:
            logger.error(f"File download error: {e}")
            if progress_callback:
                progress_callback(DownloadProgress(filename or 'file', 0, status='failed'))
            raise

    def _hook(self, d, callback):
        if callback and d['status'] == 'downloading':
            p = (d.get('downloaded_bytes', 0) / d.get('total_bytes', 1)) * 100
            callback(DownloadProgress(d.get('filename', ''), p, d.get('_speed_str', ''), d.get('_eta_str', '')))
        elif callback and d['status'] == 'finished':
            callback(DownloadProgress(d.get('filename', ''), 100, status='completed'))

_engine = None
def get_engine(path=None):
    global _engine
    if not _engine or (path and _engine.download_path != path):
        _engine = DownloadEngine(path)
    return _engine
