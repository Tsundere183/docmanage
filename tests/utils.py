"""测试工具函数"""

import string
import random
import io
import os
import tempfile


def random_string(length: int, charset: str = string.ascii_letters + string.digits) -> str:
  return "".join(random.choices(charset, k=length))


def make_text_file(size_bytes: int, suffix: str = ".txt") -> str:
  """创建指定大小的临时文本文件，返回路径"""
  fd, path = tempfile.mkstemp(suffix=suffix)
  with os.fdopen(fd, "wb") as f:
    f.write(b"A" * size_bytes)
  return path


def make_empty_file(suffix: str = ".txt") -> str:
  fd, path = tempfile.mkstemp(suffix=suffix)
  os.close(fd)
  return path


def cleanup_file(path: str):
  try:
    os.remove(path)
  except OSError:
    pass


SPECIAL_FILENAMES = [
  "测试文件.txt",
  "file with spaces.doc",
  "file<script>.txt",
  "file';DROP TABLE--.txt",
  "../../etc/passwd.txt",
  "a" * 255 + ".txt",
  "中文名称_特殊符号!@#$.pdf",
]

INVALID_EXTENSIONS = [".exe", ".bat", ".sh", ".dll", ".com"]

VALID_EXTENSIONS = [".txt", ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".jpg", ".png", ".zip"]
