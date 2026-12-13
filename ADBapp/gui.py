from PyQt6.QtWidgets import (
    QWidget,
    QPushButton,
    QTextEdit,
    QLabel,
    QLineEdit,
    QVBoxLayout,
    QGridLayout
)

from adb_manager import (
    get_devices,
    is_device_connected,
    get_manufacturer,
    get_brand,
    get_model,
    get_serial_number,
    get_android_version
)

class MainWindow(QWidget):

    def __init__(self):
        super().__init__()

        self.setWindowTitle("Android Forensics Tool")
        self.resize(800, 600)

        #
        # Device information fields
        #
        self.connection_status = QLabel("Disconnected")
        self.manufacturer = QLineEdit()
        self.brand = QLineEdit()
        self.model = QLineEdit()
        self.serial_number = QLineEdit()
        self.android_version = QLineEdit()

        self.manufacturer.setReadOnly(True)
        self.brand.setReadOnly(True)
        self.model.setReadOnly(True)
        self.serial_number.setReadOnly(True)
        self.android_version.setReadOnly(True)

        #
        # Buttons
        #
        self.detect_button = QPushButton("Detect Device")
        self.info_button = QPushButton("Get Device Info")

        self.apps_button = QPushButton("Installed Apps")
        self.screenshot_button = QPushButton("Capture Screenshot")

        self.logs_button = QPushButton("Export Logs")
        self.report_button = QPushButton("Generate Report")

        #
        # Output area
        #
        self.output = QTextEdit()
        self.output.setReadOnly(True)

        #
        # Information layout
        #
        info_layout = QGridLayout()

        info_layout.addWidget(QLabel("Manufacturer:"), 0, 0)
        info_layout.addWidget(self.manufacturer, 0, 1)

        info_layout.addWidget(QLabel("Brand:"), 1, 0)
        info_layout.addWidget(self.brand, 1, 1)

        info_layout.addWidget(QLabel("Model:"), 2, 0)
        info_layout.addWidget(self.model, 2, 1)

        info_layout.addWidget(QLabel("Serial Number:"), 3, 0)
        info_layout.addWidget(self.serial_number, 3, 1)

        info_layout.addWidget(QLabel("Android Version:"), 4, 0)
        info_layout.addWidget(self.android_version, 4, 1)


        #
        # Buttons layout
        #
        button_layout = QGridLayout()

        button_layout.addWidget(self.detect_button, 0, 0)
        button_layout.addWidget(self.info_button, 0, 1)

        button_layout.addWidget(self.apps_button, 1, 0)
        button_layout.addWidget(self.screenshot_button, 1, 1)

        button_layout.addWidget(self.logs_button, 2, 0)
        button_layout.addWidget(self.report_button, 2, 1)

        #
        # Main layout
        #
        main_layout = QVBoxLayout()

        main_layout.addWidget(
            QLabel("Connection Status")
        )

        main_layout.addWidget(
            self.connection_status
        )
        
        main_layout.addWidget(QLabel("Device Information"))
        main_layout.addLayout(info_layout)

        main_layout.addSpacing(15)

        main_layout.addLayout(button_layout)

        main_layout.addSpacing(15)

        main_layout.addWidget(QLabel("Output"))
        main_layout.addWidget(self.output)

        self.setLayout(main_layout)

        #
        # Signals
        #
        self.detect_button.clicked.connect(
            self.detect_device
        )

        self.info_button.clicked.connect(
            self.get_device_info
        )

    def detect_device(self):

        devices = get_devices()

        self.output.setText(devices)

        if is_device_connected():
            self.connection_status.setText(
                "Connected"
            )
        else:
            self.connection_status.setText(
                "Disconnected"
            )

    def get_device_info(self):

        if not is_device_connected():

            self.output.append(
                "\n[ERROR] No connected device."
            )

            return

        manufacturer = get_manufacturer()
        brand = get_brand()
        model = get_model()
        serial = get_serial_number()
        version = get_android_version()

        self.manufacturer.setText(manufacturer)
        self.brand.setText(brand)
        self.model.setText(model)
        self.serial_number.setText(serial)
        self.android_version.setText(version)

        self.output.append(
            "\n[OK] Device information collected."
        )