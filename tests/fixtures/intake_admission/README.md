# camera_language 准入回归夹具（只读）

`test_intake_admission.py` 用这里的副本在系统临时目录搭两个最小运行根，
**不再依赖手工准备的 `out/requests`，也不对正式集写入任何文件**。

| 子目录 | 内容 | 来源 |
|---|---|---|
| `requests/` | 17 个 camera_language 归档原件（与 `out/requests/` 同名同字节） | 2026-12-08 从 `out/requests/` 复制 |
| `frozen_v0.2/` | camera 归档当时 v0.2 的 64 个 YAML 快照（主库 241 ／ 条件 46 ＝ 284） | 与 `camera_language_基线.json` 的 64 个 sha256 逐一相等的冻结副本 |

规则：

1. **只读**。要改判据请改 `rulesets/`，不要改这里；改了 `frozen_v0.2` 会让
   `--camera-archive-replay` 的归档摘要（`CAMERA_ARCHIVE_SHA`）失去意义。
2. `frozen_v0.2` 是历史快照，不是可用库：现库已 302，拿现库重放 camera 归档
   必然被「旧库快照不再匹配」拒写，这是设计。要重放归档就用这份快照。
3. 校验：`sha256sum -c requests.sha256`（在 `requests/` 内）确认归档件没被改过；
   `frozen_v0.2` 的 64 个文件哈希记录在 `out/requests/camera_language_基线.json`。
