from database import (
    initialize_database,
    save_device,
    start_session,
    end_session,
    save_artifact
)

import hashlib

from datetime import datetime
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget,
    QPushButton,
    QTextEdit,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QGridLayout,
    QComboBox,
    QFileDialog,
    QMessageBox
)

from adb_manager import (
    ADBError,
    get_devices,
    get_selected_device,
    get_manufacturer,
    get_brand,
    get_model,
    get_serial_number,
    get_android_version,
    get_installed_apps,
    capture_screenshot,
    export_logs
)


class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        initialize_database()

        self.active_session_id = None
        self.active_device_serial = None

        self.setWindowTitle("Android Forensics Tool")
        self.resize(800, 650)

        # Evidence directory
        self.evidence_dir = (
            Path(__file__).resolve().parent / "evidence"
        )

        # Currently collected application data
        self.installed_apps = []
        self.apps_category = None
        self.apps_device_serial = None

        # Device information fields
        self.connection_status = QLabel("Disconnected")

        self.manufacturer = QLineEdit()
        self.brand = QLineEdit()
        self.model = QLineEdit()
        self.serial_number = QLineEdit()
        self.android_version = QLineEdit()

        self.device_fields = [
            self.manufacturer,
            self.brand,
            self.model,
            self.serial_number,
            self.android_version
        ]

        for field in self.device_fields:
            field.setReadOnly(True)

        # Main buttons
        self.detect_button = QPushButton("Detect Device")
        self.info_button = QPushButton("Get Device Info")

        self.apps_button = QPushButton("Installed Apps")
        self.screenshot_button = QPushButton("Capture Screenshot")
        self.logs_button = QPushButton("Export Logs")
        self.report_button = QPushButton("Generate Report")

        self.start_session_button = QPushButton("Start Session")
        self.end_session_button = QPushButton("End Session")

        self.end_session_button.setEnabled(False)

        self.session_status = QLabel("No active session")

        # Application category selector
        self.apps_category_combo = QComboBox()

        self.apps_category_combo.addItem(
            "All Applications", "all"
        )

        self.apps_category_combo.addItem(
            "User Applications", "user"
        )

        self.apps_category_combo.addItem(
            "System Applications", "system"
        )

        # Export button
        self.export_apps_button = QPushButton(
            "Export Apps to TXT"
        )

        self.export_apps_button.setEnabled(False)

        # Features planned for future versions
        self.report_button.setEnabled(False)

        # Output area
        self.output = QTextEdit()
        self.output.setReadOnly(True)

        # Device information layout
        info_layout = QGridLayout()

        info_layout.addWidget(
            QLabel("Manufacturer:"), 0, 0
        )
        info_layout.addWidget(self.manufacturer, 0, 1)

        info_layout.addWidget(
            QLabel("Brand:"), 1, 0
        )
        info_layout.addWidget(self.brand, 1, 1)

        info_layout.addWidget(
            QLabel("Model:"), 2, 0
        )
        info_layout.addWidget(self.model, 2, 1)

        info_layout.addWidget(
            QLabel("Serial Number:"), 3, 0
        )
        info_layout.addWidget(self.serial_number, 3, 1)

        info_layout.addWidget(
            QLabel("Android Version:"), 4, 0
        )
        info_layout.addWidget(self.android_version, 4, 1)

        # Main buttons layout
        button_layout = QGridLayout()

        button_layout.addWidget(
            self.detect_button, 0, 0
        )
        button_layout.addWidget(
            self.info_button, 0, 1
        )

        button_layout.addWidget(
            self.apps_button, 1, 0
        )
        button_layout.addWidget(
            self.screenshot_button, 1, 1
        )

        button_layout.addWidget(
            self.logs_button, 2, 0
        )
        button_layout.addWidget(
            self.report_button, 2, 1
        )

        button_layout.addWidget(
            self.start_session_button, 3, 0
        )

        button_layout.addWidget(
            self.end_session_button, 3, 1
        )

        # Installed applications layout
        apps_layout = QGridLayout()

        apps_layout.addWidget(
            QLabel("Application Category:"), 0, 0
        )

        apps_layout.addWidget(
            self.apps_category_combo, 0, 1
        )

        apps_layout.addWidget(
            self.export_apps_button, 1, 0, 1, 2
        )

        # Main layout
        main_layout = QVBoxLayout()

        main_layout.addWidget(
            QLabel("Connection Status")
        )

        main_layout.addWidget(
            self.connection_status
        )

        main_layout.addWidget(
            QLabel("Device Information")
        )

        main_layout.addLayout(info_layout)
        main_layout.addSpacing(15)

        main_layout.addLayout(button_layout)
        main_layout.addSpacing(15)

        main_layout.addWidget(
            QLabel("Installed Applications")
        )

        main_layout.addLayout(apps_layout)
        main_layout.addSpacing(15)

        main_layout.addWidget(QLabel("Forensic Session"))
        main_layout.addWidget(self.session_status)

        main_layout.addWidget(QLabel("Output"))
        main_layout.addWidget(self.output)

        self.setLayout(main_layout)

        # Signals
        self.detect_button.clicked.connect(
            self.detect_device
        )

        self.info_button.clicked.connect(
            self.get_device_info
        )

        self.apps_button.clicked.connect(
            self.show_installed_apps
        )

        self.export_apps_button.clicked.connect(
            self.export_installed_apps
        )

        self.apps_category_combo.currentIndexChanged.connect(
            self.clear_apps_cache
        )

        self.screenshot_button.clicked.connect(
            self.take_screenshot
        )

        self.logs_button.clicked.connect(
            self.export_device_logs
        )

        self.start_session_button.clicked.connect(
            self.start_forensic_session
        )

        self.end_session_button.clicked.connect(
            self.end_forensic_session
        )

    def clear_device_info(self):
        for field in self.device_fields:
            field.clear()

    def clear_apps_cache(self):
        self.installed_apps = []
        self.apps_category = None
        self.apps_device_serial = None
        self.export_apps_button.setEnabled(False)

    def show_error(self, message):
        self.output.append(
            f"\n[ERROR] {message}"
        )

        QMessageBox.warning(
            self,
            "Error",
            str(message)
        )

    def detect_device(self):
        self.clear_apps_cache()
        self.clear_device_info()

        try:
            devices = get_devices()
            self.output.setPlainText(devices)

            serial = get_selected_device()

            self.connection_status.setText(
                f"Connected: {serial}"
            )

        except ADBError as error:
            self.connection_status.setText(
                "Disconnected / Unavailable"
            )

            self.show_error(error)

    def get_device_info(self):
        try:
            serial = get_selected_device()

            manufacturer = get_manufacturer()
            brand = get_brand()
            model = get_model()
            version = get_android_version()

            self.manufacturer.setText(manufacturer)
            self.brand.setText(brand)
            self.model.setText(model)

            self.serial_number.setText(
                get_serial_number()
            )

            self.android_version.setText(version)

            self.connection_status.setText(
                f"Connected: {serial}"
            )

            self.output.append(
                "\n[OK] Device information collected."
            )

        except ADBError as error:
            self.clear_device_info()
            self.show_error(error)

    def show_installed_apps(self):
        self.clear_apps_cache()

        category = self.apps_category_combo.currentData()

        try:
            serial = get_selected_device()

            packages = get_installed_apps(category)

            if get_selected_device() != serial:
                raise ADBError(
                    "Connected device changed during collection."
                )

            self.installed_apps = packages
            self.apps_category = category
            self.apps_device_serial = serial

            self.connection_status.setText(
                f"Connected: {serial}"
            )

            category_names = {
                "all": "All Applications",
                "user": "User Applications",
                "system": "System Applications"
            }

            category_name = category_names[category]

            output_lines = [
                f"Device: {serial}",
                f"Category: {category_name}",
                f"Total packages: {len(packages)}",
                "",
                *packages
            ]

            self.output.setPlainText(
                "\n".join(output_lines)
            )

            self.export_apps_button.setEnabled(True)

        except ADBError as error:
            self.show_error(error)

    def export_installed_apps(self):
        if self.apps_category is None:
            self.show_error(
                "Collect installed applications first."
            )
            return

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        default_filename = (
            f"installed_apps_{self.apps_category}_"
            f"{timestamp}.txt"
        )

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Installed Applications",
            default_filename,
            "Text Files (*.txt)"
        )

        if not file_path:
            return

        category_names = {
            "all": "All Applications",
            "user": "User Applications",
            "system": "System Applications"
        }

        category_name = category_names[
            self.apps_category
        ]

        collection_time = datetime.now().astimezone()

        content = [
            "ANDROID FORENSICS TOOL",
            "Installed Applications Report",
            "",
            f"Device Serial: {self.apps_device_serial}",
            f"Category: {category_name}",
            f"Export Time: {collection_time.isoformat()}",
            f"Total Packages: {len(self.installed_apps)}",
            "",
            "PACKAGES",
            "--------",
            *self.installed_apps,
            ""
        ]

        try:
            self.validate_active_session()
        except ADBError as error:
            self.show_error(error)
            return
        
        try:
            Path(file_path).write_text(
                "\n".join(content),
                encoding="utf-8"
            )

            sha256 = hashlib.sha256()

            with open(file_path, "rb") as file:
                for chunk in iter(
                    lambda: file.read(1024 * 1024),
                    b""
                ):
                    sha256.update(chunk)

            hash_value = sha256.hexdigest()

            save_artifact(
                self.active_session_id,
                "installed_apps",
                file_path,
                hash_value,
                collection_time.isoformat()
            )

        except OSError as error:
            self.show_error(
                f"Could not export file: {error}"
            )
            return

        self.output.append(
            f"\n[OK] Applications exported to:\n{file_path}"
        )

        QMessageBox.information(
            self,
            "Export Successful",
            f"Application list saved to:\n{file_path}"
        )

    def save_evidence(self, prefix, extension, data, serial):
        """
        Saves evidence and calculates its SHA-256 hash.

        Returns:
            (file_path, hash_path, hash_value, timestamp)
        """

        self.evidence_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = datetime.now().astimezone()

        filename_timestamp = timestamp.strftime(
            "%Y%m%d_%H%M%S_%f"
        )

        evidence_path = (
            self.evidence_dir
            / f"{prefix}_{filename_timestamp}.{extension}"
        )

        hash_path = evidence_path.with_suffix(
            ".sha256"
        )

        # Save original bytes
        with open(evidence_path, "xb") as file:
            file.write(data)

        # Calculate hash from saved file
        sha256 = hashlib.sha256()

        with open(evidence_path, "rb") as file:
            for chunk in iter(
                lambda: file.read(1024 * 1024),
                b""
            ):
                sha256.update(chunk)

        hash_value = sha256.hexdigest()

        hash_content = (
            f"SHA-256: {hash_value}\n"
            f"File: {evidence_path.name}\n"
            f"Device Serial: {serial}\n"
            f"Collection Time: {timestamp.isoformat()}\n"
        )

        with open(
            hash_path,
            "x",
            encoding="utf-8"
        ) as file:
            file.write(hash_content)

        return evidence_path, hash_path, hash_value, timestamp

    def take_screenshot(self):
        try:
            self.validate_active_session()
            serial, screenshot_data = capture_screenshot()

            evidence_path, hash_path, hash_value, timestamp = (
                self.save_evidence(
                    "screenshot",
                    "png",
                    screenshot_data,
                    serial
                )
            )

            save_artifact(
                self.active_session_id,
                "screenshot",
                evidence_path,
                hash_value,
                timestamp.isoformat()
            )        

            self.output.append(
                "\n[OK] Screenshot captured successfully."
                f"\nDevice: {serial}"
                f"\nTime: {timestamp.isoformat()}"
                f"\nScreenshot: {evidence_path}"
                f"\nSHA-256: {hash_value}"
                f"\nHash file: {hash_path}"
            )

            QMessageBox.information(
                self,
                "Screenshot Captured",
                "Screenshot saved successfully.\n\n"
                f"Location:\n{evidence_path}\n\n"
                f"SHA-256:\n{hash_value}"
            )

        except (ADBError, OSError) as error:
            self.show_error(error)

    def export_device_logs(self):
        try:
            self.validate_active_session()
            serial, log_data = export_logs()

            evidence_path, hash_path, hash_value, timestamp = (
                self.save_evidence(
                    "logcat",
                    "txt",
                    log_data,
                    serial
                )
            )
            
            save_artifact(
                self.active_session_id,
                "logcat",
                evidence_path,
                hash_value,
                timestamp.isoformat()
            )

            self.output.append(
                "\n[OK] Android logs exported successfully."
                f"\nDevice: {serial}"
                f"\nTime: {timestamp.isoformat()}"
                f"\nLogs: {evidence_path}"
                f"\nSHA-256: {hash_value}"
                f"\nHash file: {hash_path}"
            )

            QMessageBox.information(
                self,
                "Logs Exported",
                "Android logs saved successfully.\n\n"
                f"Location:\n{evidence_path}\n\n"
                f"SHA-256:\n{hash_value}"
            )

        except (ADBError, OSError) as error:
            self.show_error(error)

    def start_forensic_session(self):
        if self.active_session_id is not None:
            self.show_error("A session is already active.")
            return

        try:
            serial = get_selected_device()

            manufacturer = get_manufacturer()
            brand = get_brand()
            model = get_model()
            version = get_android_version()

            device_id = save_device(
                serial,
                manufacturer,
                brand,
                model,
                version
            )

            session_id = start_session(device_id)

            self.active_session_id = session_id
            self.active_device_serial = serial

            self.session_status.setText(
                f"Active Session: {session_id}"
            )

            self.start_session_button.setEnabled(False)
            self.end_session_button.setEnabled(True)

            self.output.append(
                f"\n[OK] Forensic session started."
                f"\nSession ID: {session_id}"
                f"\nDevice: {serial}"
            )

        except (ADBError, OSError) as error:
            self.show_error(error)

    def end_forensic_session(self):
        if self.active_session_id is None:
            self.show_error("No active session.")
            return

        try:
            end_session(self.active_session_id)

            self.output.append(
                f"\n[OK] Session {self.active_session_id} completed."
            )

            self.active_session_id = None
            self.active_device_serial = None

            self.session_status.setText("No active session")

            self.start_session_button.setEnabled(True)
            self.end_session_button.setEnabled(False)

        except OSError as error:
            self.show_error(error)

    def validate_active_session(self):
        if self.active_session_id is None:
            raise ADBError(
                "Start a forensic session first."
            )

        serial = get_selected_device()

        if serial != self.active_device_serial:
            raise ADBError(
                "Connected device does not match "
                "the active forensic session."
            )

        return serial