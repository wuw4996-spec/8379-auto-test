# -*- coding:utf-8 -*-
"""
8379 钱包 App 自动化脚本
命令行入口

用法:
  python UA.py              创建 + 导入
  python UA.py --create     仅创建
  python UA.py --import     仅导入
  python UA.py --import-pk  直接私钥导入
  python UA.py --export     导出私钥
  python UA.py --testnet    添加 BSC 测试网 + 转账
  python UA.py --claim      领取 BSC 测试网 tBNB
  python test_cases.py      完整测试用例列表
"""
import sys
import io
# 修复 Windows GBK 终端编码
if sys.stdout.encoding and sys.stdout.encoding.upper() != "UTF-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
if sys.stderr.encoding and sys.stderr.encoding.upper() != "UTF-8":
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8")

import config as cfg
from device import Device
from flows import create_wallet, create_wallet_backup_later, \
    export_private_key, import_wallet, import_wallet_by_private_key, \
    add_bsc_testnet
from faucet_utils import claim, check_balance, get_address


def main():
    mode = "all"
    if len(sys.argv) > 1:
        mode = sys.argv[1].lstrip("-").lower()

    if mode in ("create", "c"):
        dev = Device()
        dev.clear_and_launch()
        words = create_wallet(dev)
        if words and words[1]:
            print(f"\n助记词: {' '.join(words[1:])}")

    elif mode in ("import", "i"):
        dev = Device()
        dev.clear_and_launch()
        import_wallet(dev)

    elif mode == "backup":
        dev = Device()
        dev.clear_and_launch()
        words = create_wallet_backup_later(dev)
        if words and words[1]:
            print(f"\n助记词: {' '.join(words[1:])}")

    elif mode == "export":
        dev = Device()
        # 不清数据，直接在首页操作
        pk = export_private_key(dev)
        if pk:
            print(f"\n私钥: {pk}")

    elif mode == "import-pk":
        dev = Device()
        dev.clear_and_launch()
        import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "PKWallet")

    elif mode == "pk":
        dev = Device()
        pk = export_private_key(dev)
        if pk:
            print(f"\n私钥: {pk}")
            dev.clear_and_launch()
            import_wallet_by_private_key(dev, pk, "PKWallet")

    elif mode == "testnet":
        dev = Device()
        dev.clear_and_launch()
        import_wallet_by_private_key(dev, cfg.PRIVATE_KEY, "TestWallet")
        add_bsc_testnet(dev)

    elif mode == "claim":
        print(f"\n钱包地址: {get_address(cfg.PRIVATE_KEY)}")
        bal = check_balance(get_address(cfg.PRIVATE_KEY))
        if bal > 0.001:
            print(f"已有 {bal} tBNB，无需领取")
        else:
            claim(cfg.PRIVATE_KEY, wait_manual=True)

    else:
        # 完整流程：创建 → 导出私钥 → 私钥导入 → 助记词导入
        dev = Device()
        dev.clear_and_launch()
        words = create_wallet(dev)
        if words and words[1]:
            print(f"\n创建的钱包助记词: {' '.join(words[1:])}")

        pk = export_private_key(dev)
        if pk:
            print(f"\n导出的私钥: {pk}")

        dev.clear_and_launch()
        import_wallet_by_private_key(dev, pk, "PKWallet")

        dev.clear_and_launch()
        import_wallet(dev)

    print("\n========== 全部完成 ==========")


if __name__ == "__main__":
    main()
