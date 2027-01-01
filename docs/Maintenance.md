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
| `python -B scripts/check_game_routes.py <Heaven源码目录>` | 从可信的 Heaven 副本加载 CVR 路由，使用 chezmoi 离线比对两端下载域名、顺序和策略 |
| `python -B scripts/check_game_routes.py <Heaven源码目录> --online` | 额外读取两端 GameDownloadCN 和 GameDownload，核对锁定摘要、条目差异、重叠及域名命中 |

GitHub Actions 在 UTC 01:37（北京时间 09:37）计划运行，也可以从 master 手动触发 Refresh Heaven。调度可能延迟。仅生成结果有变化且审计和测试通过才提交。推送不强制覆盖，遇到并发修改应在最新版本重新执行。iPhone 须另行更新远程主配置才能获取新的固定链接和内嵌列表。

只从 Johnshall 的 release 完整文件提取 Reject 和 Top500 直连区，避免两个独立文件更新不同步。原始名单有历史条目，直连区过滤已明确归类的后缀。广告域名不做数量裁剪，IP 拒绝不主动触发解析。生成列表使用完整策略行，供构建器内嵌，不作为远程 RULE-SET 使用。漫画平台在 `rules/Media.list` 按专用域名后缀匹配，覆盖主站、API 和图片。独立登录主机如 accounts.pixiv.net 由优先级更高的 Account.list 接管。JM 的编号代理另有根域及子域两条通配，星号比 CVR 的数字正则范围宽。保留已有广告拒绝，例如 `imp.pixiv.net`。共享 CDN 仅收录漫画专用子域。新增镜像时与 Heaven 的 `aggregate/services.yaml` 对照，重新生成并检查 `Heaven.conf`。

SteamCloud 的专用通配规则放在 Google 之前，避免存档请求命中 googleapis.com。游戏下载先匹配国内镜像和 GameDownloadCN，再匹配 SteamCDN 和 GameDownload，最后才使用综合游戏及 Microsoft 规则。育碧的 uplaypc-s-ubisoft.cdn.ubionline.com.cn 同时出现在两份下载列表，按国内优先直连。上游变更时先审查差集和交集。Porthole 的 Steam 组件使用 client-update.akamai.steamstatic.com，只有这个精确主机走 Download，头像和社区图片走 GlobalProxy，直播和视频走 Download。SteamServices 将 CM、平台和社区交给 Account，游戏服务器走 Game。SteamCN 包含全球服务，不整包直连。跨端检查离线用 Steam 父域样例，--online 额外展开两份下载列表以及两端的 Steam 域名规则，不模拟其他远程规则、GeoSite 或设备连接。

generated/sources.json 保存 Game 原文和 [OpenAI Voice 地址](https://openai.com/chatgpt-voice.json)。离线构建核对 Game 原文摘要，去掉与 35.192.0.0/12 重叠的网段及已有策略覆盖的冲突项。新出现的大网段须复核。Voice 只接受公网 IPv4 单地址前缀，按协议和目的端口生成逻辑规则。--update 刷新两者，iOS 更新主配置后生效。

[ServiceAccess](../rules/ServiceAccess.list) 放在广告表之前，仅允许列出的完整主机。学术站点依据 Windows 的 DIRECT 首页连通性设置，蜂窝网络需另测。Top500 过滤共享平台和已分类的业务域名。

Blackmatrix7 逐文件锁定到已下载的 master 提交，内容未变保留原引用。审计能发现格式错误、异常缩减、部分超宽规则、显式后缀冲突及代表性命中回归。上游摘要用于追踪变化，无法替代对内容的信任。并未模拟 Shadowrocket 的完整规则引擎、远程列表内部交叉匹配、DNS 或系统路由。上游不可达或检查失败时不发布。不要通过放宽断言强行更新。

正式版采用 C1 的独立手选组。业务组只列固定策略，节点过滤放在独立手选组。在真机测试中，混写会导致自动组和 DIRECT 选择异常。修改 scripts/groups.py 时同步检查 scripts/audit.py 的分组顺序、可见性和订阅范围，以及 scripts/test_profile.py 的 CVR 默认链、候选顺序和节点匹配用例。每日任务按仓库默认值生成，不连接桌面控制器。

修改 DNS-AntiLeak.sgmodule、rules 或 scripts/groups.py 后重建主配置。修改直连覆盖范围时执行 --update 重新过滤 Top500。源码与生成结果一起审查。若更新有问题，在 GitHub 历史选择已知可用的提交，将 Raw URL 中 master 替换为该提交完整 SHA 导入。暂停计划任务，修复后再恢复。不要提交本机导出、订阅信息、私钥或访问日志。
