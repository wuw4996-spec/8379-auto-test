# -*- coding:utf-8 -*-
"""测试币领取工具——配网 → 显示地址 → 查余额 → 引导领水 → 验证到账"""

import time
from eth_account import Account
from web3 import Web3

# BSC Testnet
BSC_TESTNET_RPC = "https://bsc-testnet-dataseed.bnbchain.org/"

FAUCET_URLS = [
    "https://testnet.bnbchain.org/faucet-smart",
    "https://faucet.quicknode.com/binance-smart-chain/bnb-testnet",
    "https://stakely.io/faucet/bsc-testnet",
]


def get_address(private_key: str) -> str:
    return Account.from_key(private_key).address


def get_web3():
    w3 = Web3(Web3.HTTPProvider(BSC_TESTNET_RPC, request_kwargs={"timeout": 15}))
    if not w3.is_connected():
        print("[faucet] 无法连接 BSC 测试网 RPC")
        return None
    return w3


def check_balance(address: str) -> float:
    w3 = get_web3()
    if not w3:
        return -1
    try:
        bal_wei = w3.eth.get_balance(address)
        bal = w3.from_wei(bal_wei, "ether")
        print(f"[faucet] 余额: {bal} tBNB")
        return float(bal)
    except Exception as e:
        print(f"[faucet] 查询失败: {e}")
        return -1


def try_api_claim(address: str) -> bool:
    """尝试各种水龙头 API"""
    import requests

    attempts = [
        {
            "url": "https://testnet.bnbchain.org/faucet-smart/api/claim",
            "json": {"address": address, "chain": "bsc-testnet"},
            "headers": {
                "Content-Type": "application/json",
                "Referer": "https://testnet.bnbchain.org/",
            },
        },
        {
            "url": "https://testnet.bnbchain.org/faucet-smart/claim",
            "json": {"address": address},
            "headers": {
                "Content-Type": "application/json",
                "Referer": "https://testnet.bnbchain.org/",
            },
        },
    ]
    for api in attempts:
        try:
            print(f"[faucet] 尝试 {api['url']} ...")
            resp = requests.post(api["url"], json=api["json"],
                                 headers=api["headers"], timeout=30)
            txt = resp.text[:200]
            print(f"  -> {resp.status_code}: {txt}")
            if resp.status_code == 200 and "txHash" in txt:
                print("[faucet] 领取成功！等待确认...")
                return True
        except Exception as e:
            print(f"  -> 错误: {e}")
    return False


def manual_guide(address: str):
    """打印水龙头领取指引"""
    print("\n" + "=" * 65)
    print(f"  钱包地址: {address}")
    print("=" * 65)
    print("  测试币需手动领取，任选一个水龙头地址输入上方地址：")
    for i, url in enumerate(FAUCET_URLS, 1):
        print(f"    {i}. {url}")
    print("=" * 65)

    try:
        import webbrowser
        webbrowser.open(FAUCET_URLS[0])
        print("[faucet] 已打开默认浏览器")
    except Exception:
        pass


def wait_for_balance(address: str, timeout: int = 300) -> bool:
    """等待余额到账，直到超时"""
    print(f"[faucet] 等待余额到账（最长 {timeout} 秒，每 30 秒检查一次）...")
    deadline = time.time() + timeout
    while time.time() < deadline:
        bal = check_balance(address)
        if bal > 0:
            print(f"[faucet] ✅ 到账！余额: {bal} tBNB")
            return True
        remain = int(deadline - time.time())
        print(f"[faucet] 余额仍为 0，{remain}s 后重试...")
        time.sleep(30)
    print("[faucet] ⏰ 等待超时")
    return False


def claim(private_key: str, wait_manual: bool = True) -> bool:
    """
    完整领水流程：
    1. 钱包地址推导
    2. 查余额（已有则跳过）
    3. 尝试 API 自动领取
    4. 引导手动领取
    5. 等待验证到账
    """
    address = get_address(private_key)
    print(f"\n{'='*65}")
    print(f"  BSC 测试网 tBNB 领取")
    print(f"{'='*65}")

    # 检查是否已有余额
    bal = check_balance(address)
    if bal > 0.001:
        print(f"[faucet] 已有 {bal} tBNB，跳过")
        return True

    # 尝试 API
    claimed = try_api_claim(address)
    if claimed:
        if wait_for_balance(address, timeout=180):
            return True

    if not wait_manual:
        print("[faucet] 跳过手动领取")
        return False

    # 手动领取引导
    manual_guide(address)

    if wait_manual:
        try:
            input("\n  领完后按 Enter 验证余额...")
        except EOFError:
            print("  跳过输入，等待 60 秒...")
            time.sleep(60)
        return wait_for_balance(address, timeout=120)

    return False
