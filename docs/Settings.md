# iOS 设置与节点

## 网络

| 位置 | 建议 |
|---|---|
| 首页全局路由 | 配置 |
| 设置 → 代理 | 类型 None，关闭共享、前置代理，兼容模式先关闭 |
| 设置 → UDP | 开启转发并确认节点支持 UDP。独立 Tailscale 模式下，日常代理建议禁用 STUN。会影响部分 WebRTC 和跨网 P2P |
| 设置 → 隧道 | 包含所有网络关，强制路由开，包含本地网络关。包含 APNs 和蜂窝服务关 |
| 按需连接 | Shadowrocket 关闭始终开启和按需连接。另检查 Tailscale 的按需设置 |
| HTTPS 解密 | 关闭，本配置不需要证书 |
| GeoIP | 开启自动更新 |
| iOS 隐私与安全性 → 本地网络 | 仅给需要发现设备的应用授权，例如 LocalSend、Unic、VoidLink |
| 订阅及配置更新 | 在客户端分别启用需要的自动更新选项。iOS 后台调度不保证准时 |

模块使用代理 DoH 解析一般域名，另设节点域名的引导 DoH，关闭系统 DNS 回退。公网 IPv6 和常见 NAT64 前缀会被拒绝，IPv6-only 网络须实测。skip-proxy 不等于路由排除。mDNS 依赖本地链路、权限和应用实现。DIRECT 不会自动给 home.arpa 或 lan 域名指定内部 DNS。家庭私有域名解析失败时先用局域网 IP，再按实际路由器为专用后缀配置分域解析。不要将家庭 DNS 地址写入公共配置。

## 策略组

从首页路牌进入总览。配置中有 15 个主入口和 15 个同名手选入口。主入口依次为 GlobalProxy、Account、AI、Google、Dev、Download、Media、Telegram、Game、Microsoft、Apple、低倍率、高倍率、Flybit、trojanflare。Final、Final 手选、自动组和故障转移组设为隐藏。

| 入口 | 默认策略 | 优先顺序 |
|---|---|---|
| GlobalProxy、Dev、Media、Game | ⭐ Default · US | F 美国 03 → 05 → US-Fallback |
| Account、AI、Google | ⭐ Default · Account | T 美国 US-02 → US-03 → US-Fallback |
| Download、Telegram、Microsoft、Apple | ⭐ Default · HK | F 香港 04 → 07 → HK-Fallback |
| 低倍率 | 💰 Default · Economy | T 荷兰 NL-04（0.1×）→ 超低倍率自动（≤0.2×）→ 低倍率自动（<1×） |
| 高倍率 | ⚡ Default · Fast | F 香港 21（3×）→ HK-Fallback |
| Flybit、trojanflare | 各自的美国自动组 | 可手动改选本来源香港自动组或同名手选组 |
| Final | GlobalProxy | 未命中其他规则的流量 |

业务组按适用范围依次列出默认策略、地区回退、DIRECT、地区自动、Auto、应急组、关联业务、倍率、供应商和同名手选入口。要固定 Dev 出口，在「Dev 手选」选节点，再在 Dev 选「Dev 手选」。恢复自动回退时将 Dev 切回 ⭐ Default · US。手选组不预置节点。两端独立保存选择，CVR 的 Proxy 对应 GlobalProxy。

US-Fallback 先尝试美国 T 自动组，再尝试美国 F 自动组。HK-Fallback 先尝试香港 F 自动组，再尝试香港 T 自动组，后者允许低倍率。AI-Fallback 按美国、日本、新加坡回退。Emergency 按香港、日本、新加坡、台湾、美国回退。跨区容灾需手动选择，恢复后切回对应 Default。

全部业务组都可选共享的「高倍率」。改动该组会影响所有指向它的业务。要让下载单独使用高倍率，在「Download 手选」中选择具体节点，再将 Download 切至「Download 手选」。下载结束后切回 ⭐ Default · HK。Auto 与普通地区自动组只保留 1 倍和未标倍率节点。

ChatGPT Voice 仅把官方 IPv4 地址的 UDP 3478 和 TCP 443 交给 AI。Wi-Fi 和蜂窝网络分别测试语音，检查客户端是否接受逻辑规则、目标节点是否支持 UDP。Apple News 走 GlobalProxy，Apple 与 Microsoft 组默认使用香港，保留 DIRECT。Netflix、Disney+、Prime Video 等主站与专用媒体域名走 Media。

更新后检查蓝色对勾，尤其是旧版的手选或 DIRECT 选择。首页节点单独选择。若客户端保留旧选择，按表手动校正一次。需要固定出口时关闭「测试并选择最快服务器」。

Default、推荐节点、分来源自动组和地区回退组每 120 秒检测一次，超时 5 秒。Emergency、AI-Fallback、Auto 和普通地区自动组每 300 秒检测一次，美国自动和低倍率自动每 600 秒，超低倍率自动每 900 秒。客户端版本可能影响隐藏、空组和嵌套回退行为。若节点缺失，先选可用的地区或机场组，再核对订阅更新、地区、编号与倍率。

订阅备注须与 use=true 的名称完全一致。静态配置不会改写设备中订阅的节点名。支持「美国-US-2-:1」「日本-OS-2-:0.6」以及原始的「日本 | 11 | *0.2」「美国-US-02-流量倍率：1.0」和标准化的「日本 [T] OS-02 · 0.6×」。客户端支持本地重命名时可为两来源分别加 [F]、[T] 标记，勿删除倍率。供应商手选组各自限定一份订阅，其余手选组使用 F-source 和 T-source。AI、Google 限美日新，Telegram 限港日新，Microsoft、Apple 限港日台新美，其余七个业务手选组可选全部有效节点。倍率手选组按倍率筛选。推荐节点按来源、地区、编号和倍率匹配，订阅内部排序由客户端决定。账号地区限制是手动候选限制，嵌套入口仍可跨区。

初次导入后检查组内实际候选、隐藏状态、策略选择和重连后的持久性。不会从桌面读取账号、订阅或选择缓存。
