#!/usr/bin/env python3
"""
探测目标系统 API 结构与页面元素，便于校准测试用例。

用法: python3 scripts/probe_target.py
"""

import json
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import requests
from tests.config import BASE_URL, USERNAME, PASSWORD, LOGIN_API_CANDIDATES, UPLOAD_API_CANDIDATES

TIMEOUT = 15


def probe():
    print(f"探测目标: {BASE_URL}\n")

    # 1. 首页
    try:
        r = requests.get(BASE_URL, timeout=TIMEOUT)
        print(f"[首页] GET / -> {r.status_code}, 长度={len(r.text)}")
        if "<title>" in r.text:
            start = r.text.index("<title>") + 7
            end = r.text.index("</title>", start)
            print(f"  标题: {r.text[start:end]}")
    except Exception as e:
        print(f"[首页] 不可达: {e}")
        return

    # 2. 前端路由
    for path in ["/login", "/data/UploadRequest"]:
        try:
            r = requests.get(BASE_URL + path, timeout=TIMEOUT)
            print(f"[路由] GET {path} -> {r.status_code}, 长度={len(r.text)}")
        except Exception as e:
            print(f"[路由] GET {path} -> 错误: {e}")

    # 3. 登录 API 探测
    print("\n--- 登录 API 探测 ---")
    for path in LOGIN_API_CANDIDATES:
        for payload in [
            {"username": USERNAME, "password": PASSWORD},
            {"userName": USERNAME, "password": PASSWORD},
            {"account": USERNAME, "password": PASSWORD},
        ]:
            try:
                r = requests.post(BASE_URL + path, json=payload, timeout=TIMEOUT)
                if r.status_code not in (404, 502, 503):
                    print(f"  POST {path} {list(payload.keys())} -> {r.status_code}")
                    print(f"    响应: {r.text[:300]}")
            except Exception:
                pass

    # 4. 上传 API 探测
    print("\n--- 上传 API 探测 ---")
    session = requests.Session()
    for path in UPLOAD_API_CANDIDATES:
        for method in ["GET", "POST", "PUT"]:
            try:
                r = session.request(method, BASE_URL + path, timeout=TIMEOUT)
                if r.status_code not in (404, 502, 503):
                    print(f"  {method} {path} -> {r.status_code}: {r.text[:200]}")
            except Exception:
                pass

    # 5. Playwright 页面元素探测
    print("\n--- 页面元素探测 (Playwright) ---")
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(BASE_URL + "/login", timeout=30000)
            inputs = page.locator("input").all()
            print(f"  登录页 input 数量: {len(inputs)}")
            for i, inp in enumerate(inputs):
                attrs = page.evaluate(
                    "(el) => ({name: el.name, type: el.type, placeholder: el.placeholder})",
                    inp.element_handle(),
                )
                print(f"    input[{i}]: {attrs}")
            buttons = page.locator("button").all()
            print(f"  登录页 button 数量: {len(buttons)}")
            for i, btn in enumerate(buttons):
                text = btn.inner_text()
                print(f"    button[{i}]: {text.strip()[:30]}")
            browser.close()
    except Exception as e:
        print(f"  Playwright 探测失败: {e}")

    print("\n探测完成。请根据输出更新 tests/config.py 中的 API 路径。")


if __name__ == "__main__":
    probe()
