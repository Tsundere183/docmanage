"""
UploadRequest 登录模块边界值测试

覆盖：空值、长度边界、错误凭证、SQL注入、XSS、特殊字符
"""

import pytest
import requests
from tests.config import BASE_URL, USERNAME, PASSWORD, LOGIN_API_CANDIDATES
from tests.utils import random_string


class TestLoginBoundary:
    """登录边界值测试"""

    @pytest.fixture(autouse=True)
    def skip_if_no_server(self, server_available):
        if not server_available:
            pytest.skip("目标服务不可达，跳过测试")

    # ---------- 正向用例 ----------

    def test_login_valid_credentials(self, session):
        """TC-L01: 正确账号密码登录成功"""
        result = self._try_login(session, USERNAME, PASSWORD)
        assert result is not None, "正确凭证应能登录"
        assert result["success"], f"登录失败: {result.get('response')}"

    # ---------- 空值边界 ----------

    @pytest.mark.parametrize("username,password,case_id", [
        ("", PASSWORD, "TC-L02"),
        (USERNAME, "", "TC-L03"),
        ("", "", "TC-L04"),
        (None, PASSWORD, "TC-L05"),
        (USERNAME, None, "TC-L06"),
    ])
    def test_login_empty_fields(self, session, username, password, case_id):
        """TC-L02~06: 用户名或密码为空应拒绝登录"""
        result = self._try_login(session, username, password)
        assert result is not None
        assert not result["success"], f"{case_id}: 空字段不应登录成功"

    # ---------- 长度边界 ----------

    @pytest.mark.parametrize("length,case_id", [
        (0, "TC-L07"),
        (1, "TC-L08"),
        (49, "TC-L09"),
        (50, "TC-L10"),
        (51, "TC-L11"),
        (100, "TC-L12"),
        (255, "TC-L13"),
    ])
    def test_login_username_length_boundary(self, session, length, case_id):
        """TC-L07~13: 用户名长度边界"""
        username = random_string(length) if length > 0 else ""
        result = self._try_login(session, username, PASSWORD)
        assert result is not None
        if length == 0:
            assert not result["success"], f"{case_id}: 空用户名应失败"
        else:
            assert not result["success"], f"{case_id}: 非法长度用户名应失败"

    @pytest.mark.parametrize("length,case_id", [
        (0, "TC-L14"),
        (5, "TC-L15"),
        (6, "TC-L16"),
        (31, "TC-L17"),
        (32, "TC-L18"),
        (33, "TC-L19"),
    ])
    def test_login_password_length_boundary(self, session, length, case_id):
        """TC-L14~19: 密码长度边界"""
        password = random_string(length) if length > 0 else ""
        result = self._try_login(session, USERNAME, password)
        assert result is not None
        if length == 6 and password == PASSWORD:
            pass  # 正确密码单独测
        else:
            assert not result["success"], f"{case_id}: 错误/边界密码应失败"

    # ---------- 错误凭证 ----------

    @pytest.mark.parametrize("username,password,case_id", [
        ("wronguser", PASSWORD, "TC-L20"),
        (USERNAME, "wrongpass", "TC-L21"),
        ("wronguser", "wrongpass", "TC-L22"),
        ("LIUDEHUI", PASSWORD, "TC-L23"),
        ("liudehui ", PASSWORD, "TC-L24"),
        (" liudehui", PASSWORD, "TC-L25"),
    ])
    def test_login_invalid_credentials(self, session, username, password, case_id):
        """TC-L20~25: 错误凭证与大小写/空格"""
        result = self._try_login(session, username, password)
        assert result is not None
        assert not result["success"], f"{case_id}: 错误凭证应拒绝"

    # ---------- 安全注入 ----------

    @pytest.mark.parametrize("payload,case_id", [
        ("' OR '1'='1", "TC-L26"),
        ("admin'--", "TC-L27"),
        ("'; DROP TABLE users;--", "TC-L28"),
        ("<script>alert(1)</script>", "TC-L29"),
        ("${7*7}", "TC-L30"),
        ("../../../etc/passwd", "TC-L31"),
    ])
    def test_login_injection_attempts(self, session, payload, case_id):
        """TC-L26~31: SQL注入/XSS/路径遍历"""
        result = self._try_login(session, payload, payload)
        assert result is not None
        assert not result["success"], f"{case_id}: 注入攻击应被拒绝"
        resp_text = str(result.get("response", ""))
        assert "error" not in resp_text.lower() or not result["success"]

    # ---------- 辅助方法 ----------

    def _try_login(self, session, username, password):
        for path in LOGIN_API_CANDIDATES:
            for key_pair in [("username", "password"), ("userName", "password"), ("account", "password")]:
                payload = {key_pair[0]: username, key_pair[1]: password}
                try:
                    r = session.post(BASE_URL + path, json=payload, timeout=10)
                    if r.status_code in (200, 201, 400, 401, 403):
                        success = self._is_login_success(r)
                        return {"success": success, "path": path, "status": r.status_code, "response": r.text[:500]}
                except requests.RequestException:
                    continue
        return None

    @staticmethod
    def _is_login_success(response) -> bool:
        try:
            data = response.json()
            code = data.get("code", data.get("status"))
            if code in (0, 200, "0", "200", "success", True):
                return True
            if data.get("token") or data.get("accessToken") or data.get("data", {}).get("token"):
                return True
            if response.status_code == 200 and "token" in response.text.lower():
                return True
        except Exception:
            pass
        return response.status_code == 200 and len(response.text) > 10 and "error" not in response.text.lower()
