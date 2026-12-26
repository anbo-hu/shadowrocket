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

从首页路牌进入总览，依次显示 30 个组。

1. 前 12 个是 GlobalProxy、Account、AI、Google、Dev、Download、Media、Telegram、Game、Microsoft、Apple、Final。
2. 接下来 12 个是同顺序的独立手选组。业务组只能选择子组，切换具体节点要回到总览打开对应的「手选」。
3. 最后是低倍率、高倍率、Flybit、trojanflare、Fallback 和 AI-Fallback。

例如在「Dev 手选」选定节点，再在「Dev」选择「Dev 手选」。改回「美国自动」即可恢复自动选择。只调整手选组时，正在使用自动组的业务保持原选择。

| 组 | 首选 / 使用方法 |
|---|---|
| GlobalProxy、Media | 美国自动。Media 也可手动选择低倍率自动或超低倍率自动 |
| Account | 手选预选美国 T US-02，可换地区自动或 DIRECT。支付、Amazon、LinkedIn、Discord 和部分独立登录主机走此组。共享验证与 AI 需要同出口时，两组请选择同一节点。 |
| AI、Google | AI 手选预选美国 T US-02。Google 默认跟随 AI，可切换到 Google 手选后独立选节点 |
| Dev | Dev 手选预选美国 US-02（T）。开发 API、Git 操作和镜像认证保留原分流 |
| Download | 低倍率自动。覆盖 GitHub Release、部分模型和软件包下载主机、Docker 专用下载主机与 SteamPipe 等 GameDownload 下载。国内镜像和 GameDownloadCN 优先直连，Steam 商店和 API 走 Game |
| Game | 手选预选 F 香港 01，可切换香港自动、DIRECT 或其他地区 |
| Telegram | 手选预选 F 新加坡 01，可选新加坡自动 |
| Microsoft、Apple | DIRECT。Xbox 认证先于 Game，Apple News 特例优先于 Apple |
| 低倍率 | 日本-OS-2-:0.6，候选为 0.x 倍节点 |
| 高倍率 | 默认 F 香港 21，匹配两份订阅中标明高倍率或已识别倍率大于 1 的节点 |
| Flybit、trojanflare | 分别预选美国 F 03 和 T US-02，允许手选本机场高倍率节点 |
| Fallback | 香港、日本、新加坡、台湾、美国依次尝试 |
| AI-Fallback | 美国、日本、新加坡依次尝试，需主动选择 |
| Final | GlobalProxy |

全部业务组都可选共享的「高倍率」。改动该组会影响所有指向它的业务。要让下载单独使用高倍率，在「Download 手选」中选择具体节点，再将 Download 切至「Download 手选」。下载结束后切回「低倍率自动」。Auto 与地区自动组只保留 1 倍和未标倍率节点，低倍率自动组单独筛选，两种故障转移只使用地区自动组。

两端独立保存选择。Proxy 对应 GlobalProxy。业务组将默认项放在首位，设置 select=0 和 policy-select-name，自动组各自在本机测速。

AI 和 Dev 通过各自手选组预选 trojanflare 美国 US-02。ChatGPT Voice 仅把官方 IPv4 地址的 UDP 3478 和 TCP 443 交给 AI。Wi-Fi 和蜂窝网络分别测试语音，检查客户端是否接受逻辑规则、目标节点是否支持 UDP。Apple News 走 GlobalProxy，Apple 与 Microsoft 的其他业务仍默认直连。Netflix、Disney+、Prime Video 等主站与专用媒体域名走 Media。

更新后从首页路牌进入「代理分组」，点组名检查蓝色对勾。首页节点单独选择。若客户端保留旧选择，按表手动校正一次，尤其检查 Game、Microsoft 和 Apple。若节点缺失，核对订阅更新、旗帜、空格及倍率后缀。需要固定出口时关闭「测试并选择最快服务器」。

自动组包括 Auto、五个地区、低倍率和超低倍率。地区测试间隔为 600 秒，美国和低倍率 900 秒，超低倍率 1800 秒。超低倍率要求不高于 0.2 倍。原生客户端可能在隐藏、空组和嵌套组显示上有版本差异。若某组为空，先选可用的地区或机场组，避免继续依赖空组。

订阅备注须与 use=true 的名称完全一致。静态配置不会改写设备中订阅的节点名。支持「美国-US-2-:1」「日本-OS-2-:0.6」以及原始的「日本 | 11 | *0.2」「美国-US-02-流量倍率：1.0」和标准化的「日本 [T] OS-02 · 0.6×」。客户端支持本地重命名时可为两来源分别加 [F]、[T] 标记，勿删除倍率。手选组仅使用 F-source 和 T-source。AI、Google 限美日新，Telegram 限港日新，Microsoft、Apple 限港日台新美，其余七组可选全部有效节点。除 Telegram 和 Game 外，手选组预选美国 US-02。账号地区限制是手动候选限制，嵌套入口仍可跨区。

初次导入后检查组内实际候选、隐藏状态、策略选择和重连后的持久性。不会从桌面读取账号、订阅或选择缓存。
