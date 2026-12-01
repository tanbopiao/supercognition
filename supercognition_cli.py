#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""超认知文集锁档守卫 CLI：self 自检（6 断言）/ demo 合成文集演示 / audit 正本巡检。

用法：
  python3 supercognition_cli.py self            # 六断言自检
  python3 supercognition_cli.py demo            # 合成文集全链演示
  python3 supercognition_cli.py audit [目录]    # 巡检文集仓，默认当前目录
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import supercognition_guard as sg  # noqa: E402

HEX_A = "c569b5175b1c72c4923695119938849acb3afdba933f12a0e4a996fa0184adf3"


def build_demo_repo(repo):
    """合成迷你文集仓：三篇（symbolic/deferred/hex）＋README 结构表。"""
    docs = os.path.join(repo, "docs")
    os.makedirs(docs, exist_ok=True)
    entries = [
        ("204_种子真值_甲_2026-12-02.md", "锁档凭证：SHA256 hash-Ω-1；Merkle-DAG 根 m\n"),
        ("205_种子真值_乙_2026-12-02.md", "锁档凭证：SHA256 与 Merkle 快照根见正式归档。\n"),
        ("206_种子真值_丙_2026-12-02.md", "锁档凭证：本地实测 SHA256 %s。\n" % HEX_A),
    ]
    for name, text in entries:
        with open(os.path.join(docs, name), "w", encoding="utf-8") as f:
            f.write(text)
    with open(os.path.join(repo, "README.md"), "w", encoding="utf-8") as f:
        f.write("| 编号 | 文件 |\n|---|---|\n| 204 | 甲 |\n| 205 | 乙 |\n| 206 | 丙 |\n")
    return entries


def cmd_self():
    """六断言自检，全过打印 PASS 并返回 0。"""
    import tempfile
    checks = []
    with tempfile.TemporaryDirectory() as td:
        build_demo_repo(td)
        docs = os.path.join(td, "docs")
        # 1. 凭证盘点四类分诊
        sym = sg.classify_credential("锁档凭证：SHA256 hash-Ω-1；Merkle-DAG 根 m\n")
        deffered = sg.classify_credential("锁档凭证：见正式归档。\n")
        ok1 = sym["type"] == "symbolic" and deffered["type"] == "deferred"
        checks.append(("凭证盘点", ok1))
        # 2. hex 互证：篡改账记哈希即现形
        path = os.path.join(docs, "206_种子真值_丙_2026-12-02.md")
        try:
            sg.verify_hex_credential(path, "f" * 64)
            ok2 = False
        except sg.TamperError:
            ok2 = True
        checks.append(("实测互证现形", ok2))
        # 3. 守卫 Merkle 基线：改一篇根即变
        first = sg.audit_repo(td)["baseline"]
        with open(path, "a", encoding="utf-8") as f:
            f.write("追加一行\n")
        second = sg.audit_repo(td)["baseline"]
        ok3 = first != second
        checks.append(("基线根变动现形", ok3))
        # 4. 文集对账：README 声称各篇均附而实缺即报
        with open(os.path.join(docs, "204_种子真值_甲_2026-12-02.md"), "w",
                  encoding="utf-8") as f:
            f.write("无凭证节\n")
        with open(os.path.join(td, "README.md"), "w", encoding="utf-8") as f:
            f.write("各篇均附本地实测 SHA256\n| 204 | 甲 |\n| 205 | 乙 |\n| 206 | 丙 |\n")
        try:
            sg.reconcile_readme(td, sorted(os.listdir(docs)))
            ok4 = False
        except sg.ReconcileError:
            ok4 = True
        checks.append(("覆盖面对账", ok4))
        # 5. 封印防篡改：改报告即现形
        report = {"repo": "demo", "findings": []}
        seal = sg.seal_report(report, "demo-key")
        try:
            sg.verify_seal(dict(report, findings=["伪造"]), "demo-key", seal)
            ok5 = False
        except sg.TamperError:
            ok5 = True
        checks.append(("封印防篡改", ok5))
        # 6. safe_mode 只读：落盘被拒
        try:
            sg.save_report(report, os.path.join(td, "r.json"), safe_mode=True)
            ok6 = False
        except sg.GuardError:
            ok6 = True
        checks.append(("safe_mode 只读", ok6))
    failed = False
    for name, ok in checks:
        print(("PASS" if ok else "FAIL") + "  " + name)
        failed |= not ok
    if failed:
        print("SELF FAIL：六断言未全过")
        return 1
    print("SELF OK：六断言全过")
    return 0


def cmd_demo():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        build_demo_repo(td)
        report = sg.audit_repo(td)
        seal = sg.seal_report(report, "demo-key")
        sg.verify_seal(report, "demo-key", seal)
        print(json.dumps({"report": report, "seal": seal}, ensure_ascii=False, indent=1))
        print("DEMO OK：合成文集全链通过，报告已封印")
    return 0


def cmd_audit(repo_dir):
    report = sg.audit_repo(repo_dir)
    key = os.environ.get("SUPERCOGNITION_GUARD_KEY")
    out = {"report": report}
    if key:
        out["seal"] = sg.seal_report(report, key)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    if report["findings"]:
        print("AUDIT：发现 %d 条，逐条见 findings" % report["findings_count"])
        return 1
    print("AUDIT OK：凭证盘点、实测互证与文集对账俱平")
    return 0


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "self"
    if cmd == "self":
        return cmd_self()
    if cmd == "demo":
        return cmd_demo()
    if cmd == "audit":
        return cmd_audit(argv[2] if len(argv) > 2 else ".")
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
