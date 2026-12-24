# 构建、更新与恢复

使用 Python 3.10+ 和 curl，不需要安装 Python 包。仓库内运行以下命令。

| 命令 | 作用 |
|---|---|
| `python -B scripts/build.py` | 使用现有生成列表和版本记录，离线重建 Heaven.conf |
| `python -B scripts/build.py --check` | 离线比较，不写文件 |
| `python -B scripts/build.py --update --check` | 联网预览。发现待更新文件会返回非零 |
| `python -B scripts/build.py --update` | 获取上游，验证候选，写入有变化的生成文件 |
| `python -B scripts/audit.py` | 检查构建一致性、策略引用、前置例外、本地网络、倍率边界与代表性域名 |
| `python -B scripts/test_profile.py` | 离线回归测试，含错误输入 |

GitHub Actions 在 UTC 01:37（北京时间 09:37）计划运行，也可以从 master 手动触发 Refresh Heaven。调度可能延迟。仅生成结果有变化且审计和测试通过才提交。推送不强制覆盖，遇到并发修改应在最新版本重新执行。iPhone 须另行更新远程主配置才能获取新的固定链接和内嵌列表。

只从 Johnshall 的 release 完整文件提取 Reject 和 Top500 直连区，避免两个独立文件更新不同步。原始名单有历史条目，直连区过滤已明确归类的后缀。广告域名不做数量裁剪，IP 拒绝不主动触发解析。生成列表使用完整策略行，供构建器内嵌，不作为远程 RULE-SET 使用。漫画平台在 `rules/Media.list` 按专用域名后缀匹配，覆盖主站、账号、API 和图片。JM 的编号代理另有根域及子域两条通配，星号比 CVR 的数字正则范围宽。保留已有广告拒绝，例如 `imp.pixiv.net`。共享 CDN 仅收录漫画专用子域。新增镜像时与 Heaven 的 `aggregate/services.yaml` 对照，重新生成并检查 `Heaven.conf`。

Blackmatrix7 逐文件锁定到已下载的 master 提交，内容未变保留原引用。审计能发现格式错误、异常缩减、部分超宽规则、显式后缀冲突及代表性命中回归。上游摘要用于追踪变化，无法替代对内容的信任。并未模拟 Shadowrocket 的完整规则引擎、远程列表内部交叉匹配、DNS 或系统路由。上游不可达或检查失败时不发布。不要通过放宽断言强行更新。

正式版采用 C1 的独立手选组。业务组只列固定策略，节点过滤放在独立手选组。在真机测试中，混写会导致自动组和 DIRECT 选择异常。修改 scripts/groups.py 时同步检查 scripts/audit.py 的分组顺序、可见性和订阅范围，以及 scripts/test_profile.py 的 Windows 选择快照。每日任务按仓库默认值生成，不连接桌面控制器。

修改 DNS-AntiLeak.sgmodule、rules 或 scripts/groups.py 后重建主配置。修改直连覆盖范围时执行 --update 重新过滤 Top500。源码与生成结果一起审查。若更新有问题，在 GitHub 历史选择已知可用的提交，将 Raw URL 中 master 替换为该提交完整 SHA 导入。暂停计划任务，修复后再恢复。不要提交本机导出、订阅信息、私钥或访问日志。
