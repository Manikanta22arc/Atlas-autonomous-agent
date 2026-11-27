import psutil


def get_system_diagnostics() -> str:
    """Returns current CPU, RAM, disk, and battery status."""
    cpu = psutil.cpu_percent(interval=0.5)
    ram = psutil.virtual_memory().percent
    disk = psutil.disk_usage("/").percent
    battery = psutil.sensors_battery()

    if battery:
        plug_state = "plugged in" if battery.power_plugged else "on battery"
        bat_str = f", battery at {battery.percent} percent ({plug_state})"
    else:
        bat_str = ""

    return (
        f"CPU load is {cpu} percent, memory usage is {ram} percent, "
        f"disk is {disk} percent full{bat_str}."
    )