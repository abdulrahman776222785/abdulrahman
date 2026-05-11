"""
Ultimate Media Downloader - Main Application
A professional desktop application for downloading videos and audio from 1000+ websites.
"""

import sys
import os
import logging
from pathlib import Path
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt, QSettings
from PyQt6.QtGui import QIcon

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('ultimate_downloader.log', encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import UI components
from src.ui.main_window import MainWindow
from src.database.db_manager import DatabaseManager


class UltimateDownloaderApp:
    """Main application controller."""

    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("Ultimate Media Downloader")
        self.app.setOrganizationName("Ultimate Media")
        self.app.setQuitOnLastWindowClosed(False)

        # Load settings
        self.settings = QSettings()

        # Initialize database
        self.db = DatabaseManager()

        # Setup application style
        self._setup_style()

        # Create main window
        self.main_window = MainWindow(self.db, self.settings)

        logger.info("Ultimate Media Downloader initialized successfully")

    def _setup_style(self):
        """Apply dark theme and global styles."""
        self.app.setStyle('Fusion')

        # Dark palette
        from PyQt6.QtGui import QPalette, QColor
        palette = QPalette()
        palette.setColor(QPalette.ColorRole.Window, QColor(26, 26, 46))
        palette.setColor(QPalette.ColorRole.WindowText, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.Base, QColor(22, 33, 62))
        palette.setColor(QPalette.ColorRole.AlternateBase, QColor(15, 52, 96))
        palette.setColor(QPalette.ColorRole.ToolTipBase, QColor(233, 69, 96))
        palette.setColor(QPalette.ColorRole.ToolTipText, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.Text, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.Button, QColor(15, 52, 96))
        palette.setColor(QPalette.ColorRole.ButtonText, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.BrightText, QColor(255, 255, 255))
        palette.setColor(QPalette.ColorRole.Link, QColor(233, 69, 96))
        palette.setColor(QPalette.ColorRole.Highlight, QColor(233, 69, 96))
        palette.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))

        self.app.setPalette(palette)

    def run(self):
        """Start the application."""
        logger.info("Starting Ultimate Media Downloader...")
        self.main_window.show()
        return self.app.exec()


def main():
    """Application entry point."""
    try:
        # Check Python version
        if sys.version_info < (3, 8):
            QMessageBox.critical(
                None,
                "Python Version Error",
                "This application requires Python 3.8 or higher."
            )
            sys.exit(1)

        # Check required dependencies
        try:
            import yt_dlp
            import PyQt6
            import ffmpeg
        except ImportError as e:
            QMessageBox.critical(
                None,
                "Missing Dependencies",
                f"Required package not found: {str(e)}\n\n"
                "Please install required packages:\n"
                "pip install yt-dlp PyQt6 ffmpeg-python"
            )
            sys.exit(1)

        # Create and run application
        app = UltimateDownloaderApp()
        sys.exit(app.run())

    except Exception as e:
        logger.critical(f"Critical error: {str(e)}", exc_info=True)
        QMessageBox.critical(
            None,
            "Critical Error",
            f"An unexpected error occurred:\n\n{str(e)}\n\n"
            "Please check the log file for details."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()