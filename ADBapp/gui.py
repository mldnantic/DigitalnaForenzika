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
    get_installed_apps
)

class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Android Forensics Tool")
        self.resize(800, 650)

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
        self.screenshot_button.setEnabled(False)
        self.logs_button.setEnabled(False)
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
            "ADB Error",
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

            # Ensure that the selected device has not changed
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
            Path(file_path).write_text(
                "\n".join(content),
                encoding="utf-8"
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