"""pytest 公共 fixture"""

import pytest
import requests
from tests.config import BASE_URL, USERNAME, PASSWORD, LOGIN_API_CANDIDATES


@pytest.fixture(scope="session")
def base_url():
    return BASE_URL


@pytest.fixture(scope="session")
def session():
    """带 cookie 的 requests 会话"""
    s = requests.Session()
    s.headers.update({"User-Agent": "UploadRequest-TestSuite/1.0"})
    return s


@pytest.fixture(scope="session")
def server_available(base_url):
    """检查目标服务是否可达"""
    try:
        r = requests.get(base_url, timeout=10)
        return r.status_code < 500
    except requests.RequestException:
        return False


@pytest.fixture(scope="session")
def login_api_path(session, base_url):
    """自动探测登录 API 路径"""
    for path in LOGIN_API_CANDIDATES:
        for payload in [
            {"username": USERNAME, "password": PASSWORD},
            {"userName": USERNAME, "password": PASSWORD},
            {"account": USERNAME, "password": PASSWORD},
        ]:
            try:
                r = session.post(
                    base_url + path,
                    json=payload,
                    timeout=10,
                )
                if r.status_code in (200, 201) and r.text:
                    data = r.json() if "json" in r.headers.get("content-type", "") else {}
                    if data.get("code") in (0, 200, "0", "200", "success") or data.get("token") or data.get("data"):
                        return path, payload
            except Exception:
                continue
    return None, None


@pytest.fixture(scope="session")
def auth_session(session, base_url, login_api_path):
    """已登录的 session（API 登录成功时返回）"""
    path, payload = login_api_path
    if path:
        session.post(base_url + path, json=payload, timeout=10)
    return session
