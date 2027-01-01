# Heaven · Shadowrocket

适用于 iPhone 和 iPad 的双订阅白名单配置。国内地址和局域网优先直连，未匹配流量交给 Final。远程串流使用独立 Tailscale App。配置包含默认节点显示名，不包含节点连接参数、订阅地址、证书或设备信息。

## 导入

1. 在 Shadowrocket 首页分别添加两份自己的订阅。将 Flybit 订阅的备注设为 `F-source`，trojanflare 设为 `T-source`。保留中文地区、倍率和编号。不要向任何公共仓库提交私人订阅。
2. 暂时关闭旧的 DNS-AntiLeak 模块和其他会覆写 DNS、路由、广告规则的模块，保留旧配置以便回切。选择「配置 → +」，导入 [Heaven.conf](https://raw.githubusercontent.com/anbo-hu/shadowrocket/master/Heaven.conf)，激活并将首页全局路由设为「配置」。
3. 按 [网络与策略组设置](docs/Settings.md) 检查节点、UDP、隧道开关和系统权限。先确认两组订阅都有节点，再从首页路牌进入代理分组，核对各业务的 Default 选择。启用 VPN 后检查规则集是否加载完成。
4. 参照 [验收及排障](docs/Troubleshooting.md) 在 Wi-Fi 和蜂窝网络上分别检查。需要远程串流时按 [Tailscale 切换说明](docs/Tailscale.md) 操作。

从 C1 测试版迁移时，更新并启用上面的正式 Heaven.conf。测试分支不跟随每日刷新。要为 Dev 固定节点，先在分组总览的「Dev 手选」选节点，再回到「Dev」选「Dev 手选」。

仅需要本地旁路和防泄露设置时，可以将 [DNS-AntiLeak.sgmodule](https://raw.githubusercontent.com/anbo-hu/shadowrocket/master/DNS-AntiLeak.sgmodule) 单独用于其他兼容配置。Heaven.conf 构建时已经合入该模块，不要重复启用。切回旧配置时按原状恢复模块。注意检查旧配置是否含有冲突的 bypass-tun、NAT64 排除和 DNS 回退。

## 配置结构

- [DNS-AntiLeak.sgmodule](DNS-AntiLeak.sgmodule) 管理隧道排除、回环、本地组播、代理 DNS、UDP 和公网 IPv6 限制。
- [rules](rules) 保存带策略的本地规则片段。认证例外先于广告，精确业务先于外部列表。YouTube 网页和 API 走 Google，视频和缩略图走 Media。Netflix 保持整站 Media。
- [账号清单](rules/Account.list) 中的支付、身份验证和独立登录主机走 Account，默认使用 ⭐ Default · Account。Pixiv 登录走 Account，图片和主站走 Media。
- 漫画平台其余请求按[域名清单](rules/Media.list)走 Media，包括 JM、E-Hentai / ExHentai、nhentai、MangaDex、WEBTOON、哔咔、Pixiv、拷贝漫画、漫画柜、包子漫画、Komiic、ColaManga 和 MangaBZ。保留前置广告拦截，不新增大陆漫画平台。
- [独立下载域名](rules/Download.list)、[Steam 国际 CDN](rules/SteamCDN.list) 和 GameDownload 走 Download，[国内镜像](rules/GameMirrors.list) 和 GameDownloadCN 直连。Download 默认使用 ⭐ Default · HK，仍可切换低倍率自动。所有业务均可选择共享高倍率组，也可通过同名手选组独立选高倍率节点。
- [scripts/groups.py](scripts/groups.py) 生成 15 个主入口和 15 个同名手选入口。手选组独立筛选订阅节点，不预选固定节点。Final 隐藏并跟随 GlobalProxy。
- GlobalProxy、Game、Dev、Media 使用美国 03 → 05，Account、Google、AI 使用 T 美国 US-02 → US-03，Telegram、Download、Microsoft、Apple 使用香港 04 → 07。推荐节点均不可用时交给同地区回退组。Microsoft、Apple 仍可手选 DIRECT。
- 低倍率使用 💰 Default · Economy，依次尝试荷兰 NL-04、超低倍率自动、低倍率自动。高倍率使用 ⚡ Default · Fast，香港 21 不可用时切到 HK-Fallback。两组的手动节点入口分别为「低倍率 手选」和「高倍率 手选」。
- [Steam 云存储](rules/SteamCloud.list) 走 Game，优先于 Google 通用规则。跨地区应急时手动选择 Emergency，恢复后切回原组。旧配置更新后请核对设备保留的选择。
- [生成来源](generated/sources.json) 记录上游提交和文件 SHA-256。广告和 Top500 直连片段内嵌于主配置，Game 列表过滤后内嵌，另外 16 份第三方业务列表用固定提交的 HTTPS 链接加载。首次联网需要能访问 GitHub Raw。
- [更新与审计](docs/Maintenance.md) 说明每日构建、回退、上游信任边界和离线复现。

## 来源和许可

[Johnshall / Moshel](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever) 的 sr_top500_whitelist_ad.conf 使用 [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)。本项目提取其中全部广告条目，规范策略大小写，给广告 IP 增加 no-resolve，过滤已归类的 Top500 直连后缀并重排。衍生的 generated/*.list 及 Heaven.conf 以相同许可共享，原始提交见来源记录。

[Blackmatrix7](https://github.com/blackmatrix7/ios_rule_script/tree/master/rule/Shadowrocket) 的规则文件通过外部引用加载，遵循其[原仓库许可](https://github.com/blackmatrix7/ios_rule_script/blob/master/LICENSE)。分流设计参考 [Heaven](https://github.com/anbo-hu/dotfiles/tree/a1d3e23a8c344c5ebcc593541831911cf35ebf45) 的公开业务规则。
