import subprocess


def run_adb_command(command):
    result = subprocess.run(
        command,
        capture_output=True,
        text=True
    )

    return result.stdout.strip()


def get_devices():
    return run_adb_command(
        ["adb", "devices"]
    )

def is_device_connected():

    devices_output = get_devices()

    lines = devices_output.splitlines()

    for line in lines[1:]:
        if "\tdevice" in line:
            return True

    return False

def get_manufacturer():
    return run_adb_command(
        ["adb", "shell", "getprop",
         "ro.product.manufacturer"]
    )


def get_model():
    return run_adb_command(
        ["adb", "shell", "getprop",
         "ro.product.model"]
    )


def get_android_version():
    return run_adb_command(
        ["adb", "shell", "getprop",
         "ro.build.version.release"]
    )

def get_brand():
    return run_adb_command(
        ["adb", "shell", "getprop",
         "ro.product.brand"]
    )


def get_serial_number():
    return run_adb_command(
        ["adb", "shell", "getprop",
         "ro.serialno"]
    )