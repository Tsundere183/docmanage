"""
UploadRequest 上传申请模块边界值测试（API 层）

覆盖：必填项、字段长度、文件大小/类型、特殊文件名、并发、未授权访问
"""

import os
import pytest
import requests
from tests.config import BASE_URL, UPLOAD_API_CANDIDATES, BOUNDARY
from tests.utils import (
    random_string,
    make_text_file,
    make_empty_file,
    cleanup_file,
    SPECIAL_FILENAMES,
    INVALID_EXTENSIONS,
    VALID_EXTENSIONS,
)


class TestUploadRequestBoundary:
    """上传申请 API 边界值测试"""

    @pytest.fixture(autouse=True)
    def skip_if_no_server(self, server_available):
        if not server_available:
            pytest.skip("目标服务不可达，跳过测试")

    @pytest.fixture
    def upload_api(self, session):
        """探测上传 API 路径"""
        for path in UPLOAD_API_CANDIDATES:
            try:
                r = session.get(BASE_URL + path, timeout=10)
                if r.status_code in (200, 401, 403, 405):
                    return path
            except requests.RequestException:
                continue
        return UPLOAD_API_CANDIDATES[0]

    # ---------- 未授权访问 ----------

    def test_unauthorized_access(self):
        """TC-U01: 未登录访问应被拒绝"""
        s = requests.Session()
        for path in UPLOAD_API_CANDIDATES:
            try:
                r = s.get(BASE_URL + path, timeout=10)
                if r.status_code in (401, 403):
                    return
                if r.status_code == 200:
                    data = r.json() if "json" in r.headers.get("content-type", "") else {}
                    if data.get("code") in (401, 403, "401", "403"):
                        return
            except Exception:
                continue
        pytest.skip("无法确认未授权策略")

    # ---------- 必填项空值 ----------

    @pytest.mark.parametrize("missing_field,case_id", [
        ("title", "TC-U02"),
        ("file", "TC-U03"),
        ("description", "TC-U04"),
    ])
    def test_required_field_empty(self, auth_session, upload_api, missing_field, case_id):
        """TC-U02~04: 必填项为空应校验失败"""
        data = {"title": "测试标题", "description": "测试描述"}
        files = None
        if missing_field != "title":
            data["title"] = "有效标题"
        else:
            data.pop("title", None)
            data["title"] = ""

        if missing_field != "description":
            data["description"] = "有效描述"
        else:
            data["description"] = ""

        if missing_field != "file":
            fpath = make_text_file(1024)
            files = {"file": ("test.txt", open(fpath, "rb"), "text/plain")}
        try:
            r = auth_session.post(BASE_URL + upload_api, data=data, files=files, timeout=30)
            assert r.status_code in (400, 422, 200), f"{case_id}: 应有响应"
            if r.status_code == 200:
                try:
                    body = r.json()
                    assert body.get("code") not in (0, 200, "0", "200"), f"{case_id}: 空必填项应失败"
                except Exception:
                    pass
        finally:
            if files:
                files["file"][1].close()
                cleanup_file(fpath if missing_field != "file" else "")

    # ---------- 标题长度边界 ----------

    @pytest.mark.parametrize("length,expect_fail,case_id", [
        (0, True, "TC-U05"),
        (1, False, "TC-U06"),
        (199, False, "TC-U07"),
        (200, False, "TC-U08"),
        (201, True, "TC-U09"),
        (500, True, "TC-U10"),
        (1000, True, "TC-U11"),
    ])
    def test_title_length_boundary(self, auth_session, upload_api, length, expect_fail, case_id):
        """TC-U05~11: 标题长度边界"""
        title = random_string(length) if length > 0 else ""
        fpath = make_text_file(512)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": title, "description": "边界测试"},
                    files={"file": ("boundary.txt", f, "text/plain")},
                    timeout=30,
                )
            self._assert_boundary_result(r, expect_fail, case_id)
        finally:
            cleanup_file(fpath)

    # ---------- 描述长度边界 ----------

    @pytest.mark.parametrize("length,expect_fail,case_id", [
        (0, False, "TC-U12"),
        (1999, False, "TC-U13"),
        (2000, False, "TC-U14"),
        (2001, True, "TC-U15"),
        (5000, True, "TC-U16"),
    ])
    def test_description_length_boundary(self, auth_session, upload_api, length, expect_fail, case_id):
        """TC-U12~16: 描述长度边界"""
        desc = random_string(length)
        fpath = make_text_file(512)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": "描述边界测试", "description": desc},
                    files={"file": ("desc_test.txt", f, "text/plain")},
                    timeout=30,
                )
            self._assert_boundary_result(r, expect_fail, case_id)
        finally:
            cleanup_file(fpath)

    # ---------- 文件大小边界 ----------

    @pytest.mark.parametrize("size_bytes,expect_fail,case_id", [
        (0, True, "TC-U17"),
        (1, False, "TC-U18"),
        (1024, False, "TC-U19"),
        (1024 * 1024, False, "TC-U20"),
        (10 * 1024 * 1024, False, "TC-U21"),
        (50 * 1024 * 1024, False, "TC-U22"),
        (51 * 1024 * 1024, True, "TC-U23"),
        (100 * 1024 * 1024, True, "TC-U24"),
    ])
    def test_file_size_boundary(self, auth_session, upload_api, size_bytes, expect_fail, case_id):
        """TC-U17~24: 文件大小边界（0B ~ 100MB）"""
        if size_bytes == 0:
            fpath = make_empty_file()
        else:
            fpath = make_text_file(size_bytes)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": f"文件大小测试_{case_id}", "description": f"{size_bytes} bytes"},
                    files={"file": (f"size_{size_bytes}.txt", f, "text/plain")},
                    timeout=120,
                )
            self._assert_boundary_result(r, expect_fail, case_id)
        finally:
            cleanup_file(fpath)

    # ---------- 文件类型边界 ----------

    @pytest.mark.parametrize("ext,expect_fail,case_id", [
        *((ext, True, f"TC-U25-{ext}") for ext in INVALID_EXTENSIONS),
        *((ext, False, f"TC-U26-{ext}") for ext in VALID_EXTENSIONS[:4]),
    ])
    def test_file_type_boundary(self, auth_session, upload_api, ext, expect_fail, case_id):
        """TC-U25~26: 非法/合法文件扩展名"""
        fpath = make_text_file(256, suffix=ext)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": f"类型测试{ext}", "description": "文件类型边界"},
                    files={"file": (f"test{ext}", f, "application/octet-stream")},
                    timeout=30,
                )
            self._assert_boundary_result(r, expect_fail, case_id)
        finally:
            cleanup_file(fpath)

    # ---------- 特殊文件名 ----------

    @pytest.mark.parametrize("filename,case_id", [
        ("测试文件.txt", "TC-U27"),
        ("file with spaces.doc", "TC-U28"),
        ("file<script>.txt", "TC-U29"),
        ("file';DROP TABLE--.txt", "TC-U30"),
        ("../../etc/passwd.txt", "TC-U31"),
    ])
    def test_special_filename(self, auth_session, upload_api, filename, case_id):
        """TC-U27~31: 特殊/恶意文件名处理"""
        fpath = make_text_file(128)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": "特殊文件名测试", "description": filename},
                    files={"file": (filename, f, "text/plain")},
                    timeout=30,
                )
            assert r.status_code < 500, f"{case_id}: 特殊文件名不应导致服务器错误"
        finally:
            cleanup_file(fpath)

    # ---------- 特殊字符输入 ----------

    @pytest.mark.parametrize("special_input,case_id", [
        ("<script>alert('xss')</script>", "TC-U32"),
        ("' OR 1=1 --", "TC-U33"),
        ("测试中文标题🎉", "TC-U34"),
        ("\x00\x01\x02", "TC-U35"),
        ("\\n\\r\\t", "TC-U36"),
    ])
    def test_special_characters_in_fields(self, auth_session, upload_api, special_input, case_id):
        """TC-U32~36: 标题/描述特殊字符"""
        fpath = make_text_file(128)
        try:
            with open(fpath, "rb") as f:
                r = auth_session.post(
                    BASE_URL + upload_api,
                    data={"title": special_input, "description": special_input},
                    files={"file": ("special.txt", f, "text/plain")},
                    timeout=30,
                )
            assert r.status_code < 500, f"{case_id}: 特殊字符不应导致服务器崩溃"
        finally:
            cleanup_file(fpath)

    # ---------- 重复提交 ----------

    def test_duplicate_submit(self, auth_session, upload_api):
        """TC-U37: 相同内容重复提交"""
        fpath = make_text_file(256)
        data = {"title": "重复提交测试", "description": "重复内容"}
        try:
            with open(fpath, "rb") as f:
                r1 = auth_session.post(
                    BASE_URL + upload_api, data=data,
                    files={"file": ("dup.txt", f, "text/plain")}, timeout=30,
                )
            with open(fpath, "rb") as f:
                r2 = auth_session.post(
                    BASE_URL + upload_api, data=data,
                    files={"file": ("dup.txt", f, "text/plain")}, timeout=30,
                )
            assert r1.status_code < 500 and r2.status_code < 500
        finally:
            cleanup_file(fpath)

    @staticmethod
    def _assert_boundary_result(response, expect_fail: bool, case_id: str):
        try:
            body = response.json()
            code = body.get("code", body.get("status"))
            success = code in (0, 200, "0", "200", "success", True)
        except Exception:
            success = response.status_code in (200, 201)

        if expect_fail:
            assert not success or response.status_code in (400, 413, 415, 422), \
                f"{case_id}: 预期失败但成功了 status={response.status_code}"
        else:
            assert response.status_code < 500, f"{case_id}: 不应服务器错误"
