import subprocess, time, os
from device import Device

dev = Device()
d = dev.d
screenshot_dir = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(screenshot_dir, exist_ok=True)

# Launch wallet app (don't clear data - keep TestWallet imported)
d.app_start("com.yz8379.wallet")
time.sleep(5)

# Navigate to home page if not already there
for i in range(3):
    if d(descriptionContains="发送").exists(timeout=1):
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)

# We should be on BNB Chain home page with TestWallet
d.screenshot(os.path.join(screenshot_dir, "sidebar_before.png"))
xml_before = d.dump_hierarchy()
with open(os.path.join(screenshot_dir, "xml_sidebar_before.txt"), "w", encoding="utf-8") as f:
    f.write(xml_before)

# Now click the hamburger menu (42, 156)
# This is the button at [0,72][83,240] in the home page header
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "42", "156"])
time.sleep(3)

# Dump XML after opening sidebar
xml_str = d.dump_hierarchy()
with open(os.path.join(screenshot_dir, "xml_sidebar_opened.txt"), "w", encoding="utf-8") as f:
    f.write(xml_str)
d.screenshot(os.path.join(screenshot_dir, "sidebar_opened.png"))

# Check what's visible
print("=== XML HIGHLIGHTS ===")
lines = xml_str.split("\n")
for line in lines:
    for kw in ["BSC", "Test", "BNB", "Chain", "钱包", "网络", "同步"]:
        if kw in line:
            print(f"  {line.strip()[:200]}")
            break

# Check if BSC-Test is visible
if "BSC-Test" in xml_str:
    print("\n>>> BSC-Test FOUND in sidebar!")
else:
    print("\n>>> BSC-Test NOT found in sidebar")

# Try swiping and check again
for i in range(6):
    subprocess.run(
        ["adb", "-s", dev.serial, "shell", "input", "swipe", "540", "900", "540", "300", "80"],
        capture_output=True,
    )
    time.sleep(1)
    xml_str2 = d.dump_hierarchy()
    if "BSC-Test" in xml_str2:
        print(f">>> BSC-Test found after swipe {i+1}!")
        break
    with open(os.path.join(screenshot_dir, f"xml_sidebar_swipe{i}.txt"), "w", encoding="utf-8") as f:
        f.write(xml_str2)
else:
    print(">>> BSC-Test still not found after 6 swipes")

# Close sidebar - tap outside
subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1000", "500"])
time.sleep(1)
print("\nDone")
