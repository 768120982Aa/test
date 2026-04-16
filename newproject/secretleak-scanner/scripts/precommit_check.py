#!/usr/bin/env python3
"""
SecretLeak Scanner — Pre-commit Hook 入口
由 pre-commit 调用，扫描暂存的文件列表。

用法（通常由 pre-commit 自动调用）:
    python scripts/precommit_check.py file1.py file2.js ...

退出码:
    0  — 未发现敏感信息，提交可以继续
    1  — 发现敏感信息，阻止提交
    2  — 扫描过程中发生错误
"""

import sys
import os
from pathlib import Path

# 将 scanner.py 所在目录加入 path
SCRIPT_DIR = Path(__file__).parent.resolve()
SCANNER_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(SCANNER_DIR))

from scanner import SecretScanner


def main():
    # 从命令行获取待扫描文件列表
    # pre-commit 会把暂存的文件路径作为参数传进来
    files = [Path(f) for f in sys.argv[1:] if os.path.isfile(f)]

    if not files:
        # 没有文件需要扫描，正常放行
        sys.exit(0)

    # 构建 patterns 文件路径
    patterns_file = SCANNER_DIR / "patterns.json"
    if not patterns_file.exists():
        print(
            f"[ERROR] patterns.json not found: {patterns_file}",
            file=sys.stderr,
        )
        sys.exit(2)

    # 初始化扫描器
    try:
        scanner = SecretScanner(str(patterns_file))
    except Exception as e:
        print(f"[ERROR] Failed to initialize scanner: {e}", file=sys.stderr)
        sys.exit(2)

    all_findings = []

    # 扫描每个文件
    for filepath in files:
        try:
            findings = scanner.scan_file(str(filepath))
            all_findings.extend(findings)
        except Exception as e:
            print(
                f"[WARN] Failed to scan {filepath}: {e}",
                file=sys.stderr,
            )

    # 打印发现
    if all_findings:
        print("\n!! SecretLeak Scanner blocked this commit:")
        print(f"   Found {len(all_findings)} secret(s):\n")
        for f in all_findings:
            severity = f.get("severity", "UNKNOWN")
            rule_id = f.get("type", "?")
            line = f.get("line", "?")
            matched = f.get("matched", "")
            print(f"   [{severity}] {rule_id} in {f['file']} line {line}")
            if matched:
                print(f"          matched: {matched[:60]}{'...' if len(matched) > 60 else ''}")
        print()
        print("Fix or remove the secrets above, then try committing again.")
        print("Tip: You can also add false positives to .secretsignore")
        sys.exit(1)
    else:
        # 没有发现敏感信息，正常放行
        sys.exit(0)


if __name__ == "__main__":
    main()
