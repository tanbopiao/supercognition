#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""超认知文集锁档守卫（supercognition_guard）

文集有凭，凭凭可勘。守卫四职：
  1. 凭证盘点——逐篇解析「锁档凭证」节，分四类：symbolic（字面凭证，照录不可复算）、
     hex（本地实测 SHA256，可复算互证）、deferred（见正式归档）、missing（无凭证节）；
  2. 实测互证——hex 类凭证重算全文件 SHA-256 对读；账记哈希若无法由仓内任何
     版本复算（如发文前工作稿口径），如实报 finding，不冒充已验证；
  3. 文集对账——README 文集结构表与 docs/ 实际文件逐篇对齐，README 声明的
     凭证覆盖面与实际盘点对账；
  4. 守卫 Merkle 基线——按守卫自定口径（逐文件 SHA-256 为叶，两两拼接取哈希向上，
     奇数叶复制末叶）计算文集基线根：后续任何一篇改动，基线根变即现形。

审计只读，safe_mode 拒绝落盘；封印 HMAC-SHA256，验封不符 TamperError。stdlib only。
"""
import hashlib
import hmac
import json
import os
import re

__version__ = "1.0.0"

CRED_HEADING = "锁档凭证"
HEX_RE = re.compile(r"(?:本地实测\s*SHA256|SHA256[：:]?\s*)([0-9a-fA-F]{64})")
SYMBOLIC_RE = re.compile(r"hash-Ω-|Merkle-DAG\s*根\s*\S+")
DEFERRED_RE = re.compile(r"见正式归档")
DOC_RE = re.compile(r"^(\d{3})_.*\.md$")
README_TABLE_ROW_RE = re.compile(r"^\|\s*(\d{3})\s*\|", re.M)


class GuardError(Exception):
    """守卫基异常。"""


class ValidationError(GuardError):
    """文集或凭证结构不合规。"""


class ReconcileError(GuardError):
    """账册对账不平。"""


class TamperError(GuardError):
    """篡改现形：哈希、基线根或封印不符。"""


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def canonical_json(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True)


# ---------- 凭证盘点 ----------

def find_credential_line(text):
    """返回锁档凭证行（含 CRED_HEADING 的行）及其行号；无则 (None, -1)。"""
    for i, line in enumerate(text.split("\n")):
        if CRED_HEADING in line:
            return line, i
    return None, -1


def classify_credential(text):
    """盘点单篇凭证，返回 {type, sha256, detail}。
    type ∈ hex / symbolic / deferred / missing；hex 类同时给出去凭证行正文哈希。"""
    line, idx = find_credential_line(text)
    if line is None:
        return {"type": "missing", "sha256": None, "detail": "无锁档凭证节"}
    m = HEX_RE.search(line)
    if m:
        lines = text.split("\n")
        body = "\n".join(lines[:idx] + lines[idx + 1:])
        return {"type": "hex", "sha256": m.group(1).lower(),
                "body_sha256": sha256_bytes(body.encode("utf-8")),
                "detail": "本地实测 SHA256（可复算互证）"}
    if DEFERRED_RE.search(line):
        return {"type": "deferred", "sha256": None, "detail": "凭证见正式归档，本文照录口径"}
    if SYMBOLIC_RE.search(line):
        return {"type": "symbolic", "sha256": None, "detail": "字面凭证，照录入档不可复算"}
    return {"type": "symbolic", "sha256": None, "detail": "凭证口径未识别，按字面凭证照录"}


def verify_hex_credential(file_path, declared):
    """hex 类凭证互证：账记哈希与全文件实算对读。
    相符返回 'whole'；不符抛 TamperError（附去凭证行正文哈希供勘误溯源）。"""
    actual = sha256_bytes(open(file_path, "rb").read())
    if actual == declared:
        return "whole"
    text = open(file_path, encoding="utf-8").read()
    cred = classify_credential(text)
    body = cred.get("body_sha256", "")
    raise TamperError(
        f"{os.path.basename(file_path)} 账记实测哈希 {declared[:16]}… 与仓内文本不符"
        f"（全文件实算 {actual[:16]}…，去凭证行 {body[:16]}…），疑为发文前工作稿口径，待勘"
    )


# ---------- 守卫 Merkle 基线 ----------

def merkle_root(leaves):
    """守卫口径 Merkle 根：叶为 64hex 字符串，两两拼接取 SHA-256 向上，奇数叶复制末叶。"""
    if not leaves:
        raise ValidationError("空叶集不构成 Merkle 根")
    layer = [l.lower() for l in leaves]
    while len(layer) > 1:
        if len(layer) % 2:
            layer.append(layer[-1])
        layer = [sha256_text(layer[i] + layer[i + 1]) for i in range(0, len(layer), 2)]
    return layer[0]


def sha256_text(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def corpus_baseline(docs_dir):
    """文集基线：按文件名排序，逐文件全内容 SHA-256 为叶，算守卫 Merkle 根。"""
    files = sorted(f for f in os.listdir(docs_dir) if DOC_RE.match(f))
    if not files:
        raise ValidationError(f"文集目录无编号文档: {docs_dir}")
    leaves = [sha256_bytes(open(os.path.join(docs_dir, f), "rb").read()) for f in files]
    return {"files": files, "leaves": leaves, "root": merkle_root(leaves)}


# ---------- 文集对账 ----------

def reconcile_readme(repo_dir, doc_files):
    """README 文集结构表与实际文档对账：编号集合须一致；
    README 若声称「各篇均附」凭证，则盘点不得有 missing。"""
    readme_path = os.path.join(repo_dir, "README.md")
    if not os.path.isfile(readme_path):
        raise ReconcileError("README 缺失，文集对账无从谈起")
    text = open(readme_path, encoding="utf-8").read()
    table_ids = set(README_TABLE_ROW_RE.findall(text))
    actual_ids = {DOC_RE.match(f).group(1) for f in doc_files}
    findings = []
    if table_ids != actual_ids:
        findings.append(
            f"README 结构表与 docs 实际文档不平：表多 {sorted(table_ids - actual_ids)}，"
            f"册多 {sorted(actual_ids - table_ids)}"
        )
    if "各篇均附" in text:
        missing = [f for f in doc_files
                   if classify_credential(open(os.path.join(repo_dir, "docs", f),
                                               encoding="utf-8").read())["type"] == "missing"]
        if missing:
            findings.append(f"README 声称各篇均附锁档凭证，实缺: {'、'.join(missing)}")
    if findings:
        raise ReconcileError("；".join(findings))
    return {"ok": True, "docs": len(doc_files), "table_rows": len(table_ids)}


# ---------- 审计与封印 ----------

def audit_repo(repo_dir, baseline_root=None):
    """只读巡检文集仓：凭证盘点＋hex 互证＋README 对账＋守卫基线根。
    baseline_root 提供时与守卫基线对读，不符报 TamperError。发现逐条入 findings。"""
    repo_dir = os.path.abspath(repo_dir)
    docs_dir = os.path.join(repo_dir, "docs")
    report = {"repo": os.path.basename(repo_dir), "docs": [], "baseline": None,
              "findings": []}
    if not os.path.isdir(docs_dir):
        report["findings"].append("docs 目录缺失")
        report["findings_count"] = len(report["findings"])
        return report
    files = sorted(f for f in os.listdir(docs_dir) if DOC_RE.match(f))
    for f in files:
        path = os.path.join(docs_dir, f)
        text = open(path, encoding="utf-8").read()
        cred = classify_credential(text)
        entry = {"file": f, "credential": cred["type"], "detail": cred["detail"]}
        if cred["type"] == "hex":
            try:
                verify_hex_credential(path, cred["sha256"])
                entry["status"] = "ok"
            except TamperError as e:
                entry["status"] = "mismatch"
                report["findings"].append(str(e))
        else:
            entry["status"] = "recorded" if cred["type"] != "missing" else "absent"
        report["docs"].append(entry)
    try:
        baseline = corpus_baseline(docs_dir)
        report["baseline"] = baseline["root"]
        if baseline_root and baseline_root != baseline["root"]:
            report["findings"].append(
                f"守卫基线根不符：账记 {baseline_root[:16]}…，实算 {baseline['root'][:16]}…，文集有改动现形"
            )
    except GuardError as e:
        report["findings"].append(str(e))
    try:
        report["reconcile_readme"] = reconcile_readme(repo_dir, files)
    except GuardError as e:
        report["findings"].append(str(e))
    report["findings_count"] = len(report["findings"])
    return report


def seal_report(report, key):
    return hmac.new(key.encode("utf-8"), canonical_json(report).encode("utf-8"),
                    hashlib.sha256).hexdigest()


def verify_seal(report, key, seal):
    if not hmac.compare_digest(seal_report(report, key), seal):
        raise TamperError("审计报告封印不符，报告遭篡改")
    return True


def save_report(report, path, safe_mode=True):
    if safe_mode:
        raise GuardError("safe_mode 下守卫只读，落盘须显式 safe_mode=False")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return path
