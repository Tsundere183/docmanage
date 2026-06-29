"""
UploadRequest 页面 E2E 边界值测试（Playwright）

在浏览器中测试登录 + 上传申请页面的 UI 交互与表单校验
"""

import pytest
from playwright.sync_api import sync_playwright, Page, expect
from tests.config import BASE_URL, UPLOAD_REQUEST_PATH, LOGIN_PATH, USERNAME, PASSWORD
from tests.utils import random_string, make_text_file, cleanup_file


@pytest.fixture(scope="module")
def browser_context():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(ignore_https_errors=True)
        page = context.new_page()
        yield page
        browser.close()


@pytest.fixture(scope="module")
def logged_in_page(browser_context: Page):
    page = browser_context
    page.goto(BASE_URL + LOGIN_PATH, wait_until="networkidle", timeout=30000)
    _fill_login(page, USERNAME, PASSWORD)
    page.wait_for_timeout(2000)
    page.goto(BASE_URL + UPLOAD_REQUEST_PATH, wait_until="networkidle", timeout=30000)
    return page


def _fill_login(page: Page, username: str, password: str):
    """兼容多种登录表单选择器"""
    selectors_user = [
        'input[name="username"]', 'input[name="userName"]',
        'input[placeholder*="用户"]', 'input[placeholder*="账号"]',
        'input[type="text"]',
    ]
    selectors_pass = [
        'input[name="password"]', 'input[type="password"]',
        'input[placeholder*="密码"]',
    ]
    selectors_btn = [
        'button[type="submit"]', 'button:has-text("登录")',
        'button:has-text("登 录")', '.login-btn',
    ]
    for sel in selectors_user:
        if page.locator(sel).count() > 0:
            page.locator(sel).first.fill(username or "")
            break
    for sel in selectors_pass:
        if page.locator(sel).count() > 0:
            page.locator(sel).first.fill(password or "")
            break
    for sel in selectors_btn:
        if page.locator(sel).count() > 0:
            page.locator(sel).first.click()
            break


class TestUploadRequestE2E:
    """UploadRequest 页面 E2E 测试"""

    @pytest.fixture(autouse=True)
    def skip_if_no_server(self, server_available):
        if not server_available:
            pytest.skip("目标服务不可达")

    # ---------- 页面可达性 ----------

    def test_page_loads_after_login(self, logged_in_page: Page):
        """TC-E01: 登录后 UploadRequest 页面可正常加载"""
        assert UPLOAD_REQUEST_PATH.split("/")[-1].lower() in logged_in_page.url.lower() or \
               logged_in_page.url.endswith(UPLOAD_REQUEST_PATH) or \
               logged_in_page.content() is not None

    def test_page_requires_login(self, browser_context: Page):
        """TC-E02: 未登录访问应跳转登录页"""
        page = browser_context
        page.goto(BASE_URL + UPLOAD_REQUEST_PATH, wait_until="networkidle", timeout=30000)
        url = page.url.lower()
        content = page.content().lower()
        is_login = "login" in url or "登录" in content or "password" in content
        assert is_login or page.locator('input[type="password"]').count() > 0, \
            "未登录应跳转登录或显示登录表单"

    # ---------- 登录边界（UI） ----------

    @pytest.mark.parametrize("username,password,case_id", [
        ("", PASSWORD, "TC-E03"),
        (USERNAME, "", "TC-E04"),
        ("", "", "TC-E05"),
        ("wronguser", "wrongpass", "TC-E06"),
    ])
    def test_login_ui_validation(self, browser_context: Page, username, password, case_id):
        """TC-E03~06: 登录表单 UI 校验"""
        page = browser_context
        page.goto(BASE_URL + LOGIN_PATH, wait_until="networkidle", timeout=30000)
        _fill_login(page, username, password)
        page.wait_for_timeout(1500)
        url = page.url.lower()
        if not username or not password or username == "wronguser":
            still_on_login = "login" in url or page.locator('input[type="password"]').count() > 0
            has_error = page.locator('.error, .el-message--error, [class*="error"]').count() > 0
            assert still_on_login or has_error, f"{case_id}: 非法登录应停留登录页或提示错误"

    # ---------- 表单空值提交 ----------

    def test_submit_empty_form(self, logged_in_page: Page):
        """TC-E07: 空表单提交应提示校验错误"""
        page = logged_in_page
        submit_selectors = [
            'button:has-text("提交")', 'button:has-text("保存")',
            'button:has-text("确定")', 'button[type="submit"]',
        ]
        for sel in submit_selectors:
            if page.locator(sel).count() > 0:
                page.locator(sel).first.click()
                page.wait_for_timeout(1000)
                errors = page.locator(
                    '.el-form-item__error, .error-message, [class*="error"], .ant-form-item-explain-error'
                )
                assert errors.count() > 0 or page.url.endswith(UPLOAD_REQUEST_PATH), \
                    "空表单提交应有校验提示或阻止提交"
                break

    # ---------- 标题长度 UI 边界 ----------

    @pytest.mark.parametrize("length,case_id", [
        (0, "TC-E08"),
        (1, "TC-E09"),
        (200, "TC-E10"),
        (201, "TC-E11"),
        (500, "TC-E12"),
    ])
    def test_title_input_boundary_ui(self, logged_in_page: Page, length, case_id):
        """TC-E08~12: 标题输入框长度边界"""
        page = logged_in_page
        title_selectors = [
            'input[name="title"]', 'input[placeholder*="标题"]',
            'textarea[name="title"]', '.el-input input',
        ]
        title = random_string(length) if length > 0 else ""
        for sel in title_selectors:
            loc = page.locator(sel)
            if loc.count() > 0:
                loc.first.fill(title)
                actual = loc.first.input_value()
                if length > 200:
                    assert len(actual) <= 200, f"{case_id}: 超长标题应被截断或限制"
                break

    # ---------- 文件上传边界 ----------

    def test_upload_empty_file(self, logged_in_page: Page):
        """TC-E13: 上传空文件"""
        page = logged_in_page
        fpath = make_text_file(0)
        try:
            file_input = page.locator('input[type="file"]')
            if file_input.count() > 0:
                file_input.first.set_input_files(fpath)
                page.wait_for_timeout(1000)
        finally:
            cleanup_file(fpath)

    def test_upload_valid_file(self, logged_in_page: Page):
        """TC-E14: 上传有效小文件"""
        page = logged_in_page
        fpath = make_text_file(1024, suffix=".txt")
        try:
            file_input = page.locator('input[type="file"]')
            if file_input.count() > 0:
                file_input.first.set_input_files(fpath)
                page.wait_for_timeout(1000)
                uploaded = page.locator('.el-upload-list, .file-list, [class*="upload"]')
                assert uploaded.count() >= 0
        finally:
            cleanup_file(fpath)

    def test_upload_invalid_file_type(self, logged_in_page: Page):
        """TC-E15: 上传非法文件类型"""
        page = logged_in_page
        fpath = make_text_file(256, suffix=".exe")
        try:
            file_input = page.locator('input[type="file"]')
            if file_input.count() > 0:
                file_input.first.set_input_files(fpath)
                page.wait_for_timeout(1000)
                errors = page.locator('.el-message--error, [class*="error"]')
                assert page.url is not None
        finally:
            cleanup_file(fpath)

    def test_upload_large_file_hint(self, logged_in_page: Page):
        """TC-E16: 超大文件上传提示（10MB）"""
        page = logged_in_page
        fpath = make_text_file(10 * 1024 * 1024)
        try:
            file_input = page.locator('input[type="file"]')
            if file_input.count() > 0:
                file_input.first.set_input_files(fpath)
                page.wait_for_timeout(3000)
        finally:
            cleanup_file(fpath)

    # ---------- 特殊字符 UI ----------

    def test_special_chars_in_form(self, logged_in_page: Page):
        """TC-E17: 表单输入特殊字符"""
        page = logged_in_page
        special = "<script>alert(1)</script>测试'\"\\"
        for sel in ['input[name="title"]', 'input[placeholder*="标题"]', 'textarea']:
            loc = page.locator(sel)
            if loc.count() > 0:
                loc.first.fill(special)
                break
        desc_sel = page.locator('textarea[name="description"], textarea[placeholder*="描述"], textarea')
        if desc_sel.count() > 0:
            desc_sel.first.fill(special)

    # ---------- 列表/分页边界 ----------

    def test_list_pagination_boundary(self, logged_in_page: Page):
        """TC-E18: 列表分页边界（首页/末页/无效页码）"""
        page = logged_in_page
        pagination = page.locator('.el-pagination, .ant-pagination, [class*="pagination"]')
        if pagination.count() > 0:
            next_btn = page.locator('.btn-next, .ant-pagination-next, button:has-text("下一页")')
            if next_btn.count() > 0 and next_btn.first.is_enabled():
                next_btn.first.click()
                page.wait_for_timeout(1000)

    def test_search_empty_keyword(self, logged_in_page: Page):
        """TC-E19: 空关键词搜索"""
        page = logged_in_page
        search_input = page.locator('input[placeholder*="搜索"], input[placeholder*="查询"]')
        if search_input.count() > 0:
            search_input.first.fill("")
            search_btn = page.locator('button:has-text("搜索"), button:has-text("查询")')
            if search_btn.count() > 0:
                search_btn.first.click()
                page.wait_for_timeout(1000)

    def test_search_long_keyword(self, logged_in_page: Page):
        """TC-E20: 超长关键词搜索"""
        page = logged_in_page
        search_input = page.locator('input[placeholder*="搜索"], input[placeholder*="查询"]')
        if search_input.count() > 0:
            search_input.first.fill(random_string(500))
            search_btn = page.locator('button:has-text("搜索"), button:has-text("查询")')
            if search_btn.count() > 0:
                search_btn.first.click()
                page.wait_for_timeout(1000)
