import hashlib
import sqlite3
import re

from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QWidget,
    QPushButton,
    QTextEdit,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QComboBox,
    QFileDialog,
    QMessageBox,
    QDialog,
    QDialogButtonBox,
    QSplitter,
    QScrollArea,
    QGroupBox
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
    export_logs,
    extract_file
)

from database import (
    initialize_database,
    save_device,
    start_session,
    end_session,
    save_artifact,
    get_latest_completed_session,
    get_active_sessions,
    interrupt_session,
    recover_interrupted_sessions
)

from report_generator import generate_report


# ============================================================
# EXTRACT FILE DIALOG
# ============================================================

class ExtractFileDialog(QDialog):

    def __init__(self, parent=None):
        super().__init__(parent)

        self.setWindowTitle("Extract File")
        self.resize(650, 180)
        self.setMinimumWidth(550)

        layout = QVBoxLayout(self)

        title = QLabel("Enter Android file path:")
        layout.addWidget(title)

        self.path_input = QLineEdit()

        self.path_input.setPlaceholderText(
            "/sdcard/Download/source.txt"
        )

        self.path_input.setMinimumHeight(35)

        layout.addWidget(self.path_input)

        example_label = QLabel(
            "Example: /sdcard/Download/source.txt"
        )

        example_label.setStyleSheet(
            "color: gray;"
        )

        layout.addWidget(example_label)

        layout.addSpacing(15)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok
            | QDialogButtonBox.StandardButton.Cancel
        )

        buttons.button(
            QDialogButtonBox.StandardButton.Ok
        ).setText("Extract")

        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        layout.addWidget(buttons)

        self.path_input.setFocus()

    def get_path(self):
        return self.path_input.text().strip()


# ============================================================
# MAIN WINDOW
# ============================================================

class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        initialize_database()

        self.active_session_id = None
        self.active_device_serial = None

        self.setWindowTitle("Android Forensics Tool")

        self.resize(1100, 700)
        self.setMinimumSize(850, 550)

        self.evidence_dir = (
            Path(__file__).resolve().parent / "evidence"
        )

        self.installed_apps = []
        self.apps_category = None
        self.apps_device_serial = None

        self.setup_ui()
        self.connect_signals()
        self.check_interrupted_sessions()

    # ========================================================
    # USER INTERFACE
    # ========================================================

    def setup_ui(self):

        # ----------------------------------------------------
        # CONNECTION STATUS
        # ----------------------------------------------------

        self.connection_status = QLabel("Disconnected")

        # ----------------------------------------------------
        # DEVICE INFORMATION
        # ----------------------------------------------------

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

        # ----------------------------------------------------
        # BUTTONS
        # ----------------------------------------------------

        self.detect_button = QPushButton("Detect Device")
        self.info_button = QPushButton("Get Device Info")

        self.apps_button = QPushButton("Installed Apps")

        self.screenshot_button = QPushButton(
            "Capture Screenshot"
        )

        self.logs_button = QPushButton("Export Logs")

        self.extract_button = QPushButton("Extract Files")

        self.report_button = QPushButton("Generate Report")

        self.start_session_button = QPushButton(
            "Start Session"
        )

        self.end_session_button = QPushButton(
            "End Session"
        )

        self.end_session_button.setEnabled(False)

        # ----------------------------------------------------
        # APPLICATION CATEGORY
        # ----------------------------------------------------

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

        self.export_apps_button = QPushButton(
            "Export Apps to TXT"
        )

        self.export_apps_button.setEnabled(False)

        # ----------------------------------------------------
        # SESSION STATUS
        # ----------------------------------------------------

        self.session_status = QLabel(
            "No active session"
        )

        # ----------------------------------------------------
        # OUTPUT LOG
        # ----------------------------------------------------

        self.output = QTextEdit()
        self.output.setReadOnly(True)

        self.output.setLineWrapMode(
            QTextEdit.LineWrapMode.WidgetWidth
        )

        self.clear_log_button = QPushButton(
            "Clear Log"
        )

        # ====================================================
        # LEFT PANEL
        # ====================================================

        left_panel = QWidget()

        left_layout = QVBoxLayout(left_panel)

        # ----------------------------------------------------
        # CONNECTION GROUP
        # ----------------------------------------------------

        connection_group = QGroupBox(
            "Connection Status"
        )

        connection_layout = QVBoxLayout()

        connection_layout.addWidget(
            self.connection_status
        )

        connection_group.setLayout(
            connection_layout
        )

        left_layout.addWidget(connection_group)

        # ----------------------------------------------------
        # DEVICE INFORMATION GROUP
        # ----------------------------------------------------

        device_group = QGroupBox(
            "Device Information"
        )

        device_layout = QGridLayout()

        labels = [
            "Manufacturer:",
            "Brand:",
            "Model:",
            "Serial Number:",
            "Android Version:"
        ]

        for row, (label, field) in enumerate(
            zip(labels, self.device_fields)
        ):
            device_layout.addWidget(
                QLabel(label), row, 0
            )

            device_layout.addWidget(
                field, row, 1
            )

        device_group.setLayout(device_layout)

        left_layout.addWidget(device_group)

        # ----------------------------------------------------
        # DEVICE ACTIONS GROUP
        # ----------------------------------------------------

        actions_group = QGroupBox(
            "Device Actions"
        )

        actions_layout = QGridLayout()

        actions_layout.addWidget(
            self.detect_button, 0, 0
        )

        actions_layout.addWidget(
            self.info_button, 0, 1
        )

        actions_layout.addWidget(
            self.apps_button, 1, 0
        )

        actions_layout.addWidget(
            self.screenshot_button, 1, 1
        )

        actions_layout.addWidget(
            self.logs_button, 2, 0
        )

        actions_layout.addWidget(
            self.extract_button, 2, 1
        )

        actions_layout.addWidget(
            self.report_button, 3, 0, 1, 2
        )

        actions_group.setLayout(
            actions_layout
        )

        left_layout.addWidget(actions_group)

        # ----------------------------------------------------
        # INSTALLED APPLICATIONS GROUP
        # ----------------------------------------------------

        apps_group = QGroupBox(
            "Installed Applications"
        )

        apps_layout = QVBoxLayout()

        apps_layout.addWidget(
            QLabel("Application Category:")
        )

        apps_layout.addWidget(
            self.apps_category_combo
        )

        apps_layout.addWidget(
            self.export_apps_button
        )

        apps_group.setLayout(apps_layout)

        left_layout.addWidget(apps_group)

        # ----------------------------------------------------
        # FORENSIC SESSION GROUP
        # ----------------------------------------------------

        session_group = QGroupBox(
            "Forensic Session"
        )

        session_layout = QVBoxLayout()

        session_layout.addWidget(
            self.session_status
        )

        session_buttons = QHBoxLayout()

        session_buttons.addWidget(
            self.start_session_button
        )

        session_buttons.addWidget(
            self.end_session_button
        )

        session_layout.addLayout(
            session_buttons
        )

        session_group.setLayout(
            session_layout
        )

        left_layout.addWidget(session_group)

        left_layout.addStretch()

        # ----------------------------------------------------
        # SCROLLABLE LEFT PANEL
        # ----------------------------------------------------

        left_scroll = QScrollArea()

        left_scroll.setWidgetResizable(True)

        left_scroll.setWidget(left_panel)

        left_scroll.setMinimumWidth(350)

        # ====================================================
        # RIGHT PANEL
        # ====================================================

        right_panel = QWidget()

        right_layout = QVBoxLayout(right_panel)

        log_header = QHBoxLayout()

        log_title = QLabel(
            "Output / Activity Log"
        )

        log_title.setStyleSheet(
            "font-weight: bold;"
            "font-size: 14px;"
        )

        log_header.addWidget(log_title)

        log_header.addStretch()

        log_header.addWidget(
            self.clear_log_button
        )

        right_layout.addLayout(log_header)

        right_layout.addWidget(
            self.output
        )

        # ====================================================
        # SPLITTER
        # ====================================================

        self.splitter = QSplitter(
            Qt.Orientation.Horizontal
        )

        self.splitter.addWidget(left_scroll)
        self.splitter.addWidget(right_panel)

        self.splitter.setChildrenCollapsible(False)

        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)

        self.splitter.setSizes([450, 650])

        # ====================================================
        # MAIN LAYOUT
        # ====================================================

        main_layout = QVBoxLayout(self)

        main_layout.addWidget(
            self.splitter
        )

    # ========================================================
    # SIGNAL CONNECTIONS
    # ========================================================

    def connect_signals(self):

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

        self.extract_button.clicked.connect(
            self.extract_device_file
        )

        self.start_session_button.clicked.connect(
            self.start_forensic_session
        )

        self.end_session_button.clicked.connect(
            self.end_forensic_session
        )

        self.report_button.clicked.connect(
            self.generate_forensic_report
        )

        self.clear_log_button.clicked.connect(
            self.clear_log
        )

    # ========================================================
    # LOG FUNCTIONS
    # ========================================================

    def log_message(self, message):

        self.output.append(
            str(message)
        )

        scrollbar = (
            self.output.verticalScrollBar()
        )

        scrollbar.setValue(
            scrollbar.maximum()
        )

    def clear_log(self):

        self.output.clear()

    def show_error(self, message):

        self.log_message(
            f"\n[ERROR] {message}"
        )

        QMessageBox.warning(
            self,
            "Error",
            str(message)
        )

    # ========================================================
    # DEVICE FUNCTIONS
    # ========================================================

    def clear_device_info(self):

        for field in self.device_fields:
            field.clear()

    def clear_apps_cache(self):

        self.installed_apps = []
        self.apps_category = None
        self.apps_device_serial = None

        self.export_apps_button.setEnabled(False)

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

            self.manufacturer.setText(
                get_manufacturer()
            )

            self.brand.setText(
                get_brand()
            )

            self.model.setText(
                get_model()
            )

            self.serial_number.setText(
                get_serial_number()
            )

            self.android_version.setText(
                get_android_version()
            )

            self.connection_status.setText(
                f"Connected: {serial}"
            )

            self.log_message(
                "\n[OK] Device information collected."
            )

        except ADBError as error:

            self.clear_device_info()
            self.show_error(error)

    # ========================================================
    # INSTALLED APPLICATIONS
    # ========================================================

    def show_installed_apps(self):

        self.clear_apps_cache()

        category = (
            self.apps_category_combo.currentData()
        )

        try:
            serial = get_selected_device()

            if self.active_session_id is not None:
                self.validate_active_session()

            packages = get_installed_apps(category)

            if get_selected_device() != serial:
                raise ADBError(
                    "Connected device changed during collection."
                )

            self.installed_apps = packages
            self.apps_category = category
            self.apps_device_serial = serial

            category_names = {
                "all": "All Applications",
                "user": "User Applications",
                "system": "System Applications"
            }

            output_lines = [
                f"Device: {serial}",
                f"Category: {category_names[category]}",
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

        try:
            serial = self.validate_active_session()

            if serial != self.apps_device_serial:
                raise ADBError(
                    "Application list belongs to another device."
                )

        except ADBError as error:
            self.show_error(error)
            return

        timestamp = datetime.now().strftime(
            "%Y%m%d_%H%M%S"
        )

        default_filename = (
            f"installed_apps_{self.apps_category}_{timestamp}.txt"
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

        collection_time = (
            datetime.now().astimezone()
        )

        content = [
            "ANDROID FORENSICS TOOL",
            "Installed Applications Report",
            "",
            f"Device Serial: {self.apps_device_serial}",
            f"Category: {category_names[self.apps_category]}",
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

            hash_value = self.calculate_file_hash(
                file_path
            )

            save_artifact(
                self.active_session_id,
                "installed_apps",
                file_path,
                hash_value,
                collection_time.isoformat()
            )

            self.log_message(
                f"\n[OK] Applications exported: {file_path}"
                f"\nSHA-256: {hash_value}"
            )

            QMessageBox.information(
                self,
                "Export Successful",
                f"Application list saved to:\n{file_path}"
            )

        except (
            OSError,
            sqlite3.Error,
            ValueError
        ) as error:
            self.show_error(error)

    # ========================================================
    # HASH FUNCTIONS
    # ========================================================

    def calculate_file_hash(self, file_path):

        sha256 = hashlib.sha256()

        with open(file_path, "rb") as file:

            for chunk in iter(
                lambda: file.read(1024 * 1024),
                b""
            ):
                sha256.update(chunk)

        return sha256.hexdigest()

    def save_evidence(
        self,
        prefix,
        extension,
        data,
        serial
    ):

        self.evidence_dir.mkdir(
            parents=True,
            exist_ok=True
        )

        timestamp = (
            datetime.now().astimezone()
        )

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

        with open(evidence_path, "xb") as file:
            file.write(data)

        hash_value = self.calculate_file_hash(
            evidence_path
        )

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

        return (
            evidence_path,
            hash_path,
            hash_value,
            timestamp
        )

    # ========================================================
    # SCREENSHOT
    # ========================================================

    def take_screenshot(self):

        try:
            serial = self.validate_active_session()

            captured_serial, screenshot_data = (
                capture_screenshot()
            )

            if captured_serial != serial:
                raise ADBError(
                    "Device changed during screenshot capture."
                )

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

            self.log_message(
                "\n[OK] Screenshot captured."
                f"\nFile: {evidence_path}"
                f"\nSHA-256: {hash_value}"
            )

            QMessageBox.information(
                self,
                "Screenshot Captured",
                f"Screenshot saved:\n{evidence_path}"
            )

        except (
            ADBError,
            OSError,
            sqlite3.Error,
            ValueError
        ) as error:
            self.show_error(error)

    # ========================================================
    # EXPORT LOGS
    # ========================================================

    def export_device_logs(self):

        try:
            serial = self.validate_active_session()

            collected_serial, log_data = export_logs()

            if collected_serial != serial:
                raise ADBError(
                    "Device changed during log collection."
                )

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

            self.log_message(
                "\n[OK] Android logs exported."
                f"\nFile: {evidence_path}"
                f"\nSHA-256: {hash_value}"
            )

            QMessageBox.information(
                self,
                "Logs Exported",
                f"Logs saved:\n{evidence_path}"
            )

        except (
            ADBError,
            OSError,
            sqlite3.Error,
            ValueError
        ) as error:
            self.show_error(error)

    # ========================================================
    # EXTRACT FILES
    # ========================================================

    def extract_device_file(self):

        try:
            serial = self.validate_active_session()

            dialog = ExtractFileDialog(self)

            if dialog.exec() != QDialog.DialogCode.Accepted:
                return

            remote_path = dialog.get_path()

            if not remote_path:
                self.show_error(
                    "File path cannot be empty."
                )
                return

            if not remote_path.startswith("/"):
                self.show_error(
                    "Enter an absolute Android path."
                )
                return

            self.evidence_dir.mkdir(
                parents=True,
                exist_ok=True
            )

            timestamp = (
                datetime.now().astimezone()
            )

            filename_timestamp = timestamp.strftime(
                "%Y%m%d_%H%M%S_%f"
            )

            original_name = remote_path.rsplit(
                "/", 1
            )[-1]

            if original_name in ("", ".", ".."):
                raise ValueError(
                    "Invalid file name."
                )

            safe_name = re.sub(
                r"[^a-zA-Z0-9._-]",
                "_",
                original_name
            )

            evidence_path = (
                self.evidence_dir
                / f"extracted_{filename_timestamp}_{safe_name}"
            )

            extracted_serial = extract_file(
                remote_path,
                evidence_path
            )

            if extracted_serial != serial:
                raise ADBError(
                    "Device changed during extraction."
                )

            hash_value = self.calculate_file_hash(
                evidence_path
            )

            hash_path = Path(
                str(evidence_path) + ".sha256"
            )

            hash_content = (
                f"SHA-256: {hash_value}\n"
                f"File: {evidence_path.name}\n"
                f"Original Path: {remote_path}\n"
                f"Device Serial: {serial}\n"
                f"Collection Time: {timestamp.isoformat()}\n"
            )

            with open(
                hash_path,
                "x",
                encoding="utf-8"
            ) as file:
                file.write(hash_content)

            save_artifact(
                self.active_session_id,
                "extracted_file",
                evidence_path,
                hash_value,
                timestamp.isoformat()
            )

            self.log_message(
                "\n[OK] File extracted successfully."
                f"\nDevice: {serial}"
                f"\nOriginal path: {remote_path}"
                f"\nSaved file: {evidence_path}"
                f"\nSHA-256: {hash_value}"
                f"\nHash file: {hash_path}"
            )

            QMessageBox.information(
                self,
                "File Extracted",
                "File extracted successfully.\n\n"
                f"Location:\n{evidence_path}\n\n"
                f"SHA-256:\n{hash_value}"
            )

        except (
            ADBError,
            OSError,
            sqlite3.Error,
            ValueError
        ) as error:
            self.show_error(error)

    # ========================================================
    # FORENSIC SESSIONS
    # ========================================================

    def start_forensic_session(self):

        if self.active_session_id is not None:
            self.show_error(
                "A session is already active."
            )
            return

        try:
            serial = get_selected_device()

            device_id = save_device(
                serial,
                get_manufacturer(),
                get_brand(),
                get_model(),
                get_android_version()
            )

            session_id = start_session(device_id)

            self.active_session_id = session_id
            self.active_device_serial = serial

            self.session_status.setText(
                f"Active Session: {session_id}"
            )

            self.start_session_button.setEnabled(False)
            self.end_session_button.setEnabled(True)

            self.log_message(
                f"\n[OK] Session {session_id} started."
                f"\nDevice: {serial}"
            )

        except (
            ADBError,
            sqlite3.Error,
            OSError
        ) as error:
            self.show_error(error)

    def end_forensic_session(self):

        if self.active_session_id is None:
            self.show_error(
                "No active session."
            )
            return

        try:
            end_session(self.active_session_id)

            self.log_message(
                f"\n[OK] Session "
                f"{self.active_session_id} completed."
            )

            self.active_session_id = None
            self.active_device_serial = None

            self.session_status.setText(
                "No active session"
            )

            self.start_session_button.setEnabled(True)
            self.end_session_button.setEnabled(False)

        except (
            sqlite3.Error,
            OSError
        ) as error:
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

    def check_interrupted_sessions(self):
        """
        Detects and recovers unfinished sessions from
        previous application executions.
        """

        try:
            active_sessions = get_active_sessions()

            if not active_sessions:
                return

            session_ids = recover_interrupted_sessions()

            self.log_message(
                "\n[WARNING] Unfinished forensic sessions detected."
            )

            for session_id in session_ids:
                self.log_message(
                    f"Session {session_id} marked as interrupted."
                )

            QMessageBox.warning(
                self,
                "Interrupted Sessions Detected",
                f"Found {len(session_ids)} unfinished session(s).\n\n"
                "They have been marked as interrupted.\n"
                "Previously collected evidence has been preserved."
            )

        except (sqlite3.Error, OSError, ValueError) as error:
            self.show_error(
                f"Session recovery failed: {error}"
            )

    # ========================================================
    # GENERATE REPORT
    # ========================================================

    def generate_forensic_report(self):

        try:
            session_id = (
                get_latest_completed_session()
            )

            if session_id is None:
                self.show_error(
                    "No completed forensic sessions found."
                )
                return

            report_path = generate_report(
                session_id
            )

            self.log_message(
                "\n[OK] Forensic report generated."
                f"\nSession ID: {session_id}"
                f"\nReport: {report_path}"
            )

            QMessageBox.information(
                self,
                "Report Generated",
                f"Report saved:\n{report_path}"
            )

        except Exception as error:
            self.show_error(
                f"Report generation failed: {error}"
            )
    def closeEvent(self, event):

        if self.active_session_id is None:
            event.accept()
            return

        message = QMessageBox(self)

        message.setWindowTitle(
            "Active Forensic Session"
        )

        message.setText(
            "A forensic session is still active."
        )

        message.setInformativeText(
            "How would you like to close the session?"
        )

        complete_button = message.addButton(
            "Complete Session",
            QMessageBox.ButtonRole.AcceptRole
        )

        interrupt_button = message.addButton(
            "Mark as Interrupted",
            QMessageBox.ButtonRole.DestructiveRole
        )

        cancel_button = message.addButton(
            "Cancel",
            QMessageBox.ButtonRole.RejectRole
        )

        message.setDefaultButton(cancel_button)

        message.exec()

        selected_button = message.clickedButton()

        if selected_button == cancel_button:
            event.ignore()
            return

        try:
            if selected_button == complete_button:

                end_session(self.active_session_id)

                self.log_message(
                    f"\n[OK] Session "
                    f"{self.active_session_id} completed."
                )

            elif selected_button == interrupt_button:

                interrupt_session(self.active_session_id)

                self.log_message(
                    f"\n[WARNING] Session "
                    f"{self.active_session_id} interrupted."
                )

            else:
                event.ignore()
                return

            self.active_session_id = None
            self.active_device_serial = None

            event.accept()

        except (sqlite3.Error, OSError, ValueError) as error:

            self.show_error(
                f"Could not close forensic session: {error}"
            )

            event.ignore()