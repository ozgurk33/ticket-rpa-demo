import ctypes
import time

ctypes.windll.shcore.SetProcessDpiAwareness(2)

import FlaUILibrary
from FlaUI.Core.Input import Mouse
from FlaUI.UIA3 import UIA3Automation

WAIT_SECONDS = 1.5
CHECK_SECONDS = 0.1


def describe(element):
    control_type = str(element.ControlType)
    automation_id = element.Properties.AutomationId.ValueOrDefault or ""
    name = element.Properties.Name.ValueOrDefault or ""
    if automation_id and not automation_id.isdigit():
        address = f"//{control_type}[@AutomationId='{automation_id}']"
    elif name:
        address = f"//{control_type}[@Name='{name}']"
    else:
        address = f"//{control_type} (no id, no name)"
    return f"{address}    name: {name}"


def main():
    automation = UIA3Automation()
    last_position = None
    still_since = time.monotonic()
    printed = True
    print("Keep the mouse still over an element. Press Ctrl+C here to stop.\n")
    while True:
        position = Mouse.Position
        coordinates = (position.X, position.Y)
        if coordinates != last_position:
            last_position = coordinates
            still_since = time.monotonic()
            printed = False
        elif not printed and time.monotonic() - still_since >= WAIT_SECONDS:
            try:
                print(describe(automation.FromPoint(position)))
            except Exception as error:
                print(f"unreadable: {error}")
            printed = True
        time.sleep(CHECK_SECONDS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
