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

从首页路牌进入总览，依次显示 33 个组。

1. 前 12 个是 GlobalProxy、Account、AI、Google、Dev、Download、Media、Telegram、Game、Microsoft、Apple、Final。
2. 接下来 12 个是同顺序的独立手选组。业务组只能选择子组，切换具体节点要回到总览打开对应的「手选」。
3. 最后是低倍率、高倍率、Flybit、trojanflare、US-Fallback、HK-Fallback、US-Stable、AI-Fallback 和 Emergency。

例如在「Dev 手选」选定节点，再在「Dev」选择「Dev 手选」。选择「US-Fallback」可启用自动切换，切回「Dev 手选」并选 F 美国 03 可恢复默认。只调整手选组时，正在使用自动组的业务保持原选择。

| 组 | 首选 / 使用方法 |
|---|---|
| GlobalProxy、Game | F 美国 03，备用 US-Fallback，Game 可选 DIRECT |
| Microsoft、Apple | 默认 DIRECT，手选组预选 F 香港 07 |
| Account、Google | T 美国 US-02，备用 US-Stable。支付、身份验证、Steam 平台会话、商店和社区使用此组 |
| AI | 默认 AI 手选，预选 T 美国 US-02，可改选 AI-Fallback。Google 仍可跟随 AI |
| Dev、Media | F 美国 03，备用 US-Fallback |
| 低倍率 | T 荷兰 NL-04（0.1 倍） |
| Download | F 香港 00（普通倍率），备用 HK-Fallback。SteamPipe 等下载使用 Download，国内镜像优先直连 |
| Telegram | F 香港 00，备用 HK-Fallback，可选香港自动或新加坡自动 |
| 高倍率 | F 香港 21（3 倍）。仅在明确选用该组或节点时使用 |
| Flybit、trojanflare | 分别预选 F 美国 07 和 T 美国 US-02 |
| US-Fallback | 美国 T 优先，备用美国 F |
| HK-Fallback | 香港 F 优先，备用香港 T，后者允许低倍率节点 |
| US-Stable | 优先 T 美国 US-02，失败后依次尝试美国 T、美国 F 自动组 |
| Emergency | 手动应急，依次尝试 HK-Fallback、日本、新加坡、台湾和 US-Fallback，恢复后切回原组 |
| AI-Fallback | US-Fallback、日本、新加坡依次尝试，需主动选择 |
| Final | 默认跟随 GlobalProxy |

全部业务组都可选共享的「高倍率」。改动该组会影响所有指向它的业务。要让下载单独使用高倍率，在「Download 手选」中选择具体节点，再将 Download 切至「Download 手选」。下载结束后将 Download 切回「Download 手选」并选 F 香港 00。Auto 与原有地区自动组只保留 1 倍和未标倍率节点。

固定节点不会自动切换。故障转移组保留为手动选项，选中后才会自动切换线路。两端独立保存选择。Proxy 对应 GlobalProxy。业务组将默认项放在首位，设置 select=0 和 policy-select-name，自动组各自在本机测速。

ChatGPT Voice 仅把官方 IPv4 地址的 UDP 3478 和 TCP 443 交给 AI。Wi-Fi 和蜂窝网络分别测试语音，检查客户端是否接受逻辑规则、目标节点是否支持 UDP。Apple News 走 GlobalProxy，Apple 与 Microsoft 的其他业务默认直连。Netflix、Disney+、Prime Video 等主站与专用媒体域名走 Media。

更新后从首页路牌进入「代理分组」，点组名检查蓝色对勾。首页节点单独选择。若客户端保留旧选择，按表手动校正一次，尤其检查 Game、Microsoft 和 Apple。若节点缺失，核对订阅更新、旗帜、空格及倍率后缀。需要固定出口时关闭「测试并选择最快服务器」。

五个故障转移组每 300 秒检测一次，超时 5 秒。四个分来源的地区自动组和 T-US-02 每 600 秒检测一次。T-US-02 仅匹配 T 订阅中普通倍率的美国 US-02。原有自动组包括 Auto、五个地区、低倍率和超低倍率。地区测试间隔为 600 秒，美国和低倍率 900 秒，超低倍率 1800 秒。超低倍率要求不高于 0.2 倍。原生客户端可能在隐藏、空组和嵌套组显示上有版本差异。若某组为空，先选可用的地区或机场组，避免继续依赖空组。

订阅备注须与 use=true 的名称完全一致。静态配置不会改写设备中订阅的节点名。支持「美国-US-2-:1」「日本-OS-2-:0.6」以及原始的「日本 | 11 | *0.2」「美国-US-02-流量倍率：1.0」和标准化的「日本 [T] OS-02 · 0.6×」。客户端支持本地重命名时可为两来源分别加 [F]、[T] 标记，勿删除倍率。手选组仅使用 F-source 和 T-source。AI、Google 限美日新，Telegram 限港日新，Microsoft、Apple 限港日台新美，其余七组可选全部有效节点。预选依赖节点名精确匹配，订阅内部排序由客户端决定。账号地区限制是手动候选限制，嵌套入口仍可跨区。

初次导入后检查组内实际候选、隐藏状态、策略选择和重连后的持久性。不会从桌面读取账号、订阅或选择缓存。
