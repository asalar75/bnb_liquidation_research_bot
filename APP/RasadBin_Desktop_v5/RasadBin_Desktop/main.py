"""RasadBin Desktop - Aave V3 BNB Chain Liquidation Scanner"""
import sys
from pathlib import Path
import logging

# Add app directory to path
app_dir = Path(__file__).parent.resolve()
sys.path.insert(0, str(app_dir))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from gui.main_window import MainWindow
from database.db import init_db

# Configure logging
log_dir = app_dir / "logs"
log_dir.mkdir(exist_ok=True)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(log_dir / "rasadbin.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("rasadbin")


def main():
    logger.info("Starting RasadBin Desktop v1.0.0")
    
    # Initialize database
    db_path = app_dir / "database" / "rasadbin.db"
    db_path.parent.mkdir(exist_ok=True)
    init_db(str(db_path))
    
    # Create application
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setApplicationName("RasadBin Desktop")
    app.setApplicationVersion("1.0.0")
    app.setStyle("Fusion")
    
    # Create and show main window
    window = MainWindow()
    window.show()
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
