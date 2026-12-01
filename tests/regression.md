# 回归记录（regression）

## R1 合成文集全链回归
合成迷你文集（symbolic/deferred/hex 三类凭证＋README 结构表），守卫全链应按类分诊：
symbolic/deferred 照录不报、hex 互证、README 对账平、守卫 Merkle 基线可复算、
封印验封通过、safe_mode 拒绝落盘。对应 `supercognition_cli.py demo` 与
`test_supercognition_guard.py::TestSealAndAudit::test_audit_clean_corpus_no_findings`。

## R2 正本巡检真实数据回归（2026-12-02 实测）
对正本仓 `supercognition_cli.py audit .` 实测口径：
- 7 篇文集凭证四类分诊：3 篇 symbolic（204 推论/205/206，字面凭证 hash-Ω-… 照录）、
  2 篇 hex（207/208，账记「本地实测 SHA256」）、1 篇 deferred（209，见正式归档）、
  1 篇 missing（204 黎曼，无锁档凭证节）；
- 207/208 账记哈希与仓内任何版本（含首发 d3c4532、去凭证行变体）均不符，自指+发文前
  工作稿口径，守卫如实报 2 条待勘发现，不冒充已验证；
- README 声称「各篇均附本地实测 SHA256 与 Merkle 快照根」，与实际覆盖面不符，报 1 条；
- 守卫基线根按逐文件 SHA-256 为叶、两两拼接向上（奇数复制末叶）口径建立，后续任何
  一篇改动基线根变即现形。
回归口径：symbolic/deferred 恒不报；hex 2 条与 README 覆盖面 1 条为已知待勘，修复后归零。

## R3 防篡改回归
账记哈希错记、基线根错记（文集被改）、README 结构表错行、覆盖面虚报、报告改一字
五类篡改，守卫必须分别现形（TamperError/ReconcileError），不得静默放行。
对应 TestCredential／TestMerkleBaseline／TestReconcile／TestSealAndAudit 各篡改用例。
