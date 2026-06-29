#!/usr/bin/env python3
"""一键运行 UploadRequest 测试并生成报告"""

import subprocess
import sys
import datetime


def main():
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    report = f"test_report_{timestamp}.html"

    print("=" * 60)
    print("UploadRequest 模块自动化测试")
    print("目标: http://192.168.130.58:5173/data/UploadRequest")
    print("=" * 60)

    cmd = [
        sys.executable, "-m", "pytest",
        "tests/",
        "-v",
        "--tb=short",
        f"--html={report}",
        "--self-contained-html",
    ]

    result = subprocess.run(cmd)
    print(f"\n报告已生成: {report}")
    return result.returncode


if __name__ == "__main__":
    sys.exit(main())
