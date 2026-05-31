import subprocess, time, os
from device import Device

dev = Device()
d = dev.d
screenshot_dir = os.path.join(os.path.dirname(__file__), "screenshots")
os.makedirs(screenshot_dir, exist_ok=True)

def dump(tag):
    xml = d.dump_hierarchy()
    with open(os.path.join(screenshot_dir, f"sw_{tag}.txt"), "w", encoding="utf-8") as f:
        f.write(xml)
    d.screenshot(os.path.join(screenshot_dir, f"sw_{tag}.png"))

d.app_start("com.yz8379.wallet")
time.sleep(8)

xml = d.dump_hierarchy()
for _ in range(5):
    if "发送" in xml or "TestWallet" in xml:
        print("Found wallet home page!")
        break
    if "导入钱包" in xml:
        print("Found welcome page")
        break
    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "keyevent", "KEYCODE_BACK"])
    time.sleep(1)
    xml = d.dump_hierarchy()

dump("current_state")
xml = d.dump_hierarchy()

if "发送" in xml or "TestWallet" in xml:
    print("=== Proceeding with network switch test ===")

    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "126", "156"])
    time.sleep(2)
    dump("step1_tap_network")
    xml = d.dump_hierarchy()

    if "节点管理" in xml:
        print("Step1: Node Management page opened")
    else:
        print("Step1: Did not open Node Management")

    subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", "1024", "156"])
    time.sleep(2)
    dump("step2_tap_more")
    xml = d.dump_hierarchy()

    if "节点设置" in xml:
        print("Step2: Node Settings opened")
    elif "BSC-Test" in xml:
        print("Step2: BSC-Test is visible")

    bst = d(descriptionContains="BSC-Test")
    if bst.exists():
        b = bst.info.get("visibleBounds") or bst.info.get("bounds")
        cx = (b["left"] + b["right"]) // 2
        cy = (b["top"] + b["bottom"]) // 2
        print(f"Clicking BSC-Test at ({cx}, {cy})")
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "tap", str(cx), str(cy)])
        time.sleep(5)
        dump("step3_after_switch")
        xml2 = d.dump_hierarchy()
        if "发送" in xml2:
            print(">>> SUCCESS: 'send' found on BSC-Test!")
        elif "TestWallet" in xml2:
            print(">>> TestWallet visible after switch")
        else:
            print(">>> Switch done, checking page content:")
            for line in xml2.split("\n"):
                if 'content-desc=' in line and len(line) < 300:
                    desc_start = line.find('content-desc="')
                    if desc_start >= 0:
                        desc = line[desc_start+14:]
                        desc_end = desc.find('"')
                        if desc_end > 0:
                            desc = desc[:desc_end]
                            if desc.strip():
                                print(f"  {desc[:120]}")
    else:
        print("BSC-Test NOT found")
        subprocess.run(["adb", "-s", dev.serial, "shell", "input", "swipe", "540", "1700", "540", "400", "50"])
        time.sleep(1.5)
        bst2 = d(descriptionContains="BSC-Test")
        if bst2.exists():
            print("BSC-Test found after scroll")
        else:
            print("BSC-Test still not found after scroll")
            dump("after_scroll")

print("\nDone")
