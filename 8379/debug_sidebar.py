import subprocess, time, os
from device import Device

dev = Device()
d = dev.d
screenshot_dir = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(screenshot_dir, exist_ok=True)

# Make sure we're on home page
for i in range(3):
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

# Open hamburger menu
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(3)

# Screenshot
d.screenshot(os.path.join(screenshot_dir, "debug_sidebar.png"))

# XML dump
xml_str = d.dump_hierarchy()
with open(os.path.join(screenshot_dir, "xml_debug_sidebar.txt"), "w", encoding="utf-8") as f:
    f.write(xml_str)

# Also test swiping
for i in range(3):
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "swipe", "540", "900", "540", "300", "80"],
        capture_output=True,
    )
    time.sleep(0.8)
    xml_str2 = d.dump_hierarchy()
    with open(os.path.join(screenshot_dir, f"xml_debug_sidebar_swipe{i}.txt"), "w", encoding="utf-8") as f:
        f.write(xml_str2)

print("Done - check debug_sidebar screenshots/XML")
