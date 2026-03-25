from __future__ import annotations

import logging
import shutil
from pathlib import Path

from flask import current_app

from .importer import CSVImportResult, CSVImporter


class FileWatcher:
    """Monitor a directory for DelverLens CSV files and import them."""

    def __init__(self, csv_dir: Path, imported_subdir: Path, interval: float = 30.0) -> None:
        self.csv_dir = Path(csv_dir)
        self.imported_subdir = self.csv_dir / imported_subdir
        self.interval = interval
        self.importer = CSVImporter()
        self.imported_subdir.mkdir(parents=True, exist_ok=True)

    def scan_and_process(self) -> None:
        if not self.csv_dir.exists():
            logging.debug("CSV directory %s does not exist, creating", self.csv_dir)
            self.csv_dir.mkdir(parents=True, exist_ok=True)
            return

        for csv_path in self.csv_dir.glob("*.csv"):
            logging.info("Processing CSV file: %s", csv_path)
            try:
                result = self.importer.import_file(csv_path)
                logging.info(
                    "Imported %d cards (%d new, %d updated) from %s",
                    result.total_rows,
                    result.created,
                    result.updated,
                    csv_path.name,
                )
                self._move_to_imported(csv_path)
            except Exception:
                logging.exception("Failed to import %s", csv_path)
                self._handle_failed_file(csv_path)

    def _move_to_imported(self, csv_path: Path) -> None:
        target = self.imported_subdir / csv_path.name
        counter = 1
        while target.exists():
            target = self.imported_subdir / f"{csv_path.stem}_{counter}{csv_path.suffix}"
            counter += 1
        shutil.move(str(csv_path), target)

    def _handle_failed_file(self, csv_path: Path) -> None:
        error_dir = self.csv_dir / "errors"
        error_dir.mkdir(parents=True, exist_ok=True)
        target = error_dir / csv_path.name
        counter = 1
        while target.exists():
            target = error_dir / f"{csv_path.stem}_{counter}{csv_path.suffix}"
            counter += 1
        shutil.move(str(csv_path), target)
        logging.error("Moved failed CSV %s to %s", csv_path, target)
