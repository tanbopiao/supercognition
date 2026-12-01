#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""示例：合成迷你文集，走凭证盘点→实测互证→Merkle 基线→对账→封印全链。"""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from supercognition_cli import build_demo_repo  # noqa: E402
import supercognition_guard as sg  # noqa: E402


def main():
    with tempfile.TemporaryDirectory() as td:
        build_demo_repo(td)
        report = sg.audit_repo(td)
        seal = sg.seal_report(report, "example-key")
        sg.verify_seal(report, "example-key", seal)
        print(json.dumps(report, ensure_ascii=False, indent=1))
        print("EXAMPLE OK：合成文集全链通过")
    return 0


if __name__ == "__main__":
    sys.exit(main())
