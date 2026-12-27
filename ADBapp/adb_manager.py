import subprocess


class ADBError(Exception):
    """Exception raised when an ADB command fails."""
    pass


def run_adb_command(command, timeout=30):
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout
        )

    except FileNotFoundError:
        raise ADBError(
            "ADB was not found. Check your PATH configuration."
        )

    except subprocess.TimeoutExpired:
        raise ADBError(
            "ADB command timed out."
        )

    except OSError as error:
        raise ADBError(str(error))

    if result.returncode != 0:
        raise ADBError(
            result.stderr.strip()
            or result.stdout.strip()
            or "Unknown ADB error."
        )

    return result.stdout.strip()


def run_adb_binary_command(command, timeout=60):
    """
    Executes an ADB command and returns raw bytes.
    """

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            timeout=timeout
        )

    except FileNotFoundError:
        raise ADBError(
            "ADB was not found. Check your PATH configuration."
        )

    except subprocess.TimeoutExpired:
        raise ADBError(
            "ADB command timed out."
        )

    except OSError as error:
        raise ADBError(str(error))

    if result.returncode != 0:
        error_message = result.stderr.decode(
            "utf-8",
            errors="replace"
        ).strip()

        raise ADBError(
            error_message or "ADB command failed."
        )

    return result.stdout


def get_devices():
    return run_adb_command(["adb", "devices"])


def get_connected_devices():
    output = get_devices()
    devices = []

    for line in output.splitlines()[1:]:
        parts = line.split()

        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])

    return devices


def get_selected_device():
    devices = get_connected_devices()

    if not devices:
        raise ADBError(
            "No connected and authorized Android device."
        )

    if len(devices) > 1:
        raise ADBError(
            "Multiple devices detected. "
            "Connect only one device."
        )

    return devices[0]


def is_device_connected():
    return len(get_connected_devices()) > 0


def run_device_command(arguments, timeout=30):
    serial = get_selected_device()

    return run_adb_command(
        ["adb", "-s", serial] + arguments,
        timeout=timeout
    )


def get_manufacturer():
    return run_device_command([
        "shell", "getprop", "ro.product.manufacturer"
    ])


def get_brand():
    return run_device_command([
        "shell", "getprop", "ro.product.brand"
    ])


def get_model():
    return run_device_command([
        "shell", "getprop", "ro.product.model"
    ])


def get_serial_number():
    return get_selected_device()


def get_android_version():
    return run_device_command([
        "shell", "getprop", "ro.build.version.release"
    ])


def get_installed_apps(category="all"):
    arguments = ["shell", "pm", "list", "packages"]

    if category == "user":
        arguments.append("-3")

    elif category == "system":
        arguments.append("-s")

    elif category != "all":
        raise ValueError("Invalid application category.")

    output = run_device_command(
        arguments,
        timeout=60
    )

    packages = []

    for line in output.splitlines():
        line = line.strip()

        if line.startswith("package:"):
            package = line.removeprefix("package:").strip()

            if package:
                packages.append(package)

    return sorted(set(packages))


def capture_screenshot():
    """
    Captures a screenshot from the Android device.

    Returns:
        (device_serial, screenshot_bytes)
    """

    serial = get_selected_device()

    command = [
        "adb",
        "-s",
        serial,
        "exec-out",
        "screencap",
        "-p"
    ]

    screenshot_data = run_adb_binary_command(
        command,
        timeout=60
    )

    png_signature = b"\x89PNG\r\n\x1a\n"

    if not screenshot_data.startswith(png_signature):
        raise ADBError(
            "Invalid screenshot data received from device."
        )

    return serial, screenshot_data


def export_logs():
    """
    Collects available Android logcat logs.

    Returns:
        (device_serial, log_bytes)
    """

    serial = get_selected_device()

    command = [
        "adb",
        "-s",
        serial,
        "logcat",
        "-d"
    ]

    log_data = run_adb_binary_command(
        command,
        timeout=120
    )

    if not log_data:
        raise ADBError(
            "No log data received from device."
        )

    return serial, log_data

def extract_file(remote_path, local_path):
    """
    Downloads a file from an Android device using ADB.

    Args:
        remote_path: Path on the Android device.
        local_path: Destination path on the computer.

    Returns:
        Device serial number.
    """

    from pathlib import Path

    serial = get_selected_device()

    if not remote_path or not remote_path.startswith("/"):
        raise ADBError(
            "Enter a valid absolute Android file path."
        )

    destination = Path(local_path)

    if destination.exists():
        raise ADBError(
            "Destination file already exists."
        )

    command = [
        "adb",
        "-s",
        serial,
        "pull",
        remote_path,
        str(destination)
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=180
        )

    except FileNotFoundError:
        raise ADBError("ADB was not found.")

    except subprocess.TimeoutExpired:
        raise ADBError("File extraction timed out.")

    except OSError as error:
        raise ADBError(str(error))

    if result.returncode != 0:
        raise ADBError(
            result.stderr.strip()
            or result.stdout.strip()
            or "File extraction failed."
        )

    if not destination.is_file():
        raise ADBError(
            "ADB did not create the expected file."
        )

    return serial