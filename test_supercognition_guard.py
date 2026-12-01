#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""supercognition_guard 单元测试：凭证盘点、实测互证、Merkle 基线、文集对账、封印。
全部用例基于临时目录合成文集，不依赖仓内正本。"""
import hashlib
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import supercognition_guard as sg  # noqa: E402


class FixtureBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = self.tmp.name
        self.docs = os.path.join(self.repo, "docs")
        os.makedirs(self.docs)

    def write_doc(self, name, text):
        path = os.path.join(self.docs, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def write_readme(self, text):
        path = os.path.join(self.repo, "README.md")
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path


HEX = "c569b5175b1c72c4923695119938849acb3afdba933f12a0e4a996fa0184adf3"


class TestCredential(FixtureBase):
    def test_hex_credential_classified(self):
        text = "# 篇\n\n锁档凭证：本地实测 SHA256 %s，Merkle 快照根 abcd。\n" % HEX
        cred = sg.classify_credential(text)
        self.assertEqual(cred["type"], "hex")
        self.assertEqual(cred["sha256"], HEX)

    def test_symbolic_credential_classified(self):
        text = "锁档凭证：SHA256 hash-Ω-974231303833350011001400150019001000050014001300190012；Merkle-DAG 根 merk-root-3c47b2\n"
        self.assertEqual(sg.classify_credential(text)["type"], "symbolic")

    def test_deferred_credential_classified(self):
        text = "锁档凭证：SHA256 与 Merkle 快照根见正式归档；版本只增不覆盖。\n"
        self.assertEqual(sg.classify_credential(text)["type"], "deferred")

    def test_missing_credential_classified(self):
        self.assertEqual(sg.classify_credential("# 无凭证节\n")["type"], "missing")

    def test_hex_match_whole_file_ok(self):
        text = "# 篇\n正文\n"
        path = self.write_doc("204_种子真值_测试篇_2026-12-02.md", text)
        digest = sg.sha256_bytes(open(path, "rb").read())
        self.assertEqual(sg.verify_hex_credential(path, digest), "whole")

    def test_hex_mismatch_raises_tamper(self):
        text = "# 篇\n锁档凭证：本地实测 SHA256 %s。\n" % HEX
        path = self.write_doc("205_种子真值_测试篇_2026-12-02.md", text)
        with self.assertRaises(sg.TamperError):
            sg.verify_hex_credential(path, HEX)


class TestMerkleBaseline(FixtureBase):
    def test_merkle_two_leaves(self):
        a, b = "a" * 64, "b" * 64
        expect = sg.sha256_text(a + b)
        self.assertEqual(sg.merkle_root([a, b]), expect)

    def test_merkle_odd_leaf_duplicated(self):
        a, b, c = "a" * 64, "b" * 64, "c" * 64
        expect = sg.sha256_text(sg.sha256_text(a + b) + sg.sha256_text(c + c))
        self.assertEqual(sg.merkle_root([a, b, c]), expect)

    def test_empty_leaves_raise(self):
        with self.assertRaises(sg.ValidationError):
            sg.merkle_root([])

    def test_baseline_changes_on_edit(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md", "甲")
        self.write_doc("205_种子真值_乙_2026-12-02.md", "乙")
        root1 = sg.corpus_baseline(self.docs)["root"]
        self.write_doc("205_种子真值_乙_2026-12-02.md", "乙改")
        root2 = sg.corpus_baseline(self.docs)["root"]
        self.assertNotEqual(root1, root2)


class TestReconcile(FixtureBase):
    def test_readme_table_ok(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md", "甲")
        self.write_readme("| 编号 | 文件 |\n|---|---|\n| 204 | 甲 |\n")
        rep = sg.reconcile_readme(self.repo, ["204_种子真值_甲_2026-12-02.md"])
        self.assertTrue(rep["ok"])

    def test_readme_table_mismatch_raises(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md", "甲")
        self.write_readme("| 999 | 幽篇 |\n")
        with self.assertRaises(sg.ReconcileError):
            sg.reconcile_readme(self.repo, ["204_种子真值_甲_2026-12-02.md"])

    def test_readme_coverage_claim_checked(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md", "无凭证节")
        self.write_readme("各篇均附本地实测 SHA256\n| 204 | 甲 |\n")
        with self.assertRaises(sg.ReconcileError):
            sg.reconcile_readme(self.repo, ["204_种子真值_甲_2026-12-02.md"])


class TestSealAndAudit(FixtureBase):
    def test_seal_verify_ok(self):
        report = {"repo": "x", "findings": []}
        seal = sg.seal_report(report, "key")
        self.assertTrue(sg.verify_seal(report, "key", seal))

    def test_tampered_report_raises(self):
        report = {"repo": "x", "findings": []}
        seal = sg.seal_report(report, "key")
        report["findings"] = ["被抹掉的发现"]
        with self.assertRaises(sg.TamperError):
            sg.verify_seal(report, "key", seal)

    def test_safe_mode_blocks_write(self):
        with self.assertRaises(sg.GuardError):
            sg.save_report({}, os.path.join(self.repo, "r.json"), safe_mode=True)

    def test_audit_clean_corpus_no_findings(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md",
                       "锁档凭证：SHA256 hash-Ω-1；Merkle-DAG 根 m\n")
        self.write_doc("205_种子真值_乙_2026-12-02.md",
                       "锁档凭证：SHA256 与 Merkle 快照根见正式归档。\n")
        self.write_readme("| 204 | 甲 |\n| 205 | 乙 |\n")
        rep = sg.audit_repo(self.repo)
        self.assertEqual(rep["findings"], [])
        self.assertTrue(rep["reconcile_readme"]["ok"])

    def test_audit_reports_hex_mismatch_as_finding(self):
        # 与真实语料同款口径：账记哈希写在文内，无法与全文件自指吻合，守卫如实报待勘
        self.write_doc("204_种子真值_甲_2026-12-02.md",
                       "锁档凭证：本地实测 SHA256 %s。\n" % HEX)
        self.write_doc("205_种子真值_乙_2026-12-02.md",
                       "锁档凭证：SHA256 hash-Ω-1；Merkle-DAG 根 m\n")
        self.write_readme("| 204 | 甲 |\n| 205 | 乙 |\n")
        rep = sg.audit_repo(self.repo)
        self.assertEqual(rep["findings_count"], 1)
        self.assertIn("待勘", rep["findings"][0])

    def test_audit_baseline_mismatch_detects_edit(self):
        self.write_doc("204_种子真值_甲_2026-12-02.md", "甲")
        self.write_readme("| 204 | 甲 |\n")
        first = sg.audit_repo(self.repo)
        with open(os.path.join(self.docs, "204_种子真值_甲_2026-12-02.md"), "w",
                  encoding="utf-8") as f:
            f.write("甲暗改")
        rep = sg.audit_repo(self.repo, baseline_root=first["baseline"])
        self.assertGreaterEqual(rep["findings_count"], 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
