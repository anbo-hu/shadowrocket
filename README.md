# Shadowrocket Anti-Leak Module

可叠加在任意基础 `.conf` 分流配置之上的 Shadowrocket 防泄露模块，同时防止 **IPv6 / DNS / WebRTC** 泄露，并兼容 **独立 Tailscale App、LocalDevVPN（SideStore / StikDebug / JIT）及局域网同步/串流工具（UniClipboard、VoidLink / Apollo、LocalSend）**。

## 1. 模块导入

- **Raw URL**：
  ```text
  https://raw.githubusercontent.com/anbo-hu/shadowrocket/master/DNS-AntiLeak.sgmodule
  ```
- **导入步骤**：Shadowrocket 底栏 `配置` → `模块` → 右上角 `+` → 粘贴上方链接下载并启用。

## 2. 模块内策略说明（`DNS-AntiLeak.sgmodule`）

| 项目 | 配置值 | 作用 |
|---|---|---|
| `ipv6` / `prefer-ipv6` | `true` / `false` | 开启 `ipv6 = true` 让 TUN 接管系统 IPv6 路由，避免设为 `false` 时 iOS 原生 Wi-Fi / 5G 公网 IPv6 绕过 TUN 裸连（尤其是 WebRTC / STUN） |
| `[Rule]` 公网 IPv6 拦截 | `IP-CIDR6,2000::/3,REJECT,no-resolve`<br>`IP-CIDR6,64:ff9b::/96,REJECT,no-resolve` | 精准拦截全球公网 IPv6 与 NAT64，迫使应用回退走 IPv4 代理；天然放行回环 `::1/128`、链路本地 `fe80::/10` 及 Tailscale / LocalDevVPN 等本地 ULA（`fc00::/7`） |
| `dns-server` | `https://1.1.1.1/dns-query#proxy, https://8.8.8.8/dns-query#proxy` | 强制走代理的 IP 型 DoH，避免首次解析 DoH 域名时向本地 DNS 暴露 |
| `proxy-dns-server` | `https://223.5.5.5/dns-query, https://1.12.12.12/dns-query` | 仅用于解析代理节点自身域名，使用国内 IP 型加密 DoH 防运营商 UDP 53 劫持 |
| 系统 DNS 回退控制 | `dns-fallback-system = false`<br>`dns-direct-system = false`<br>`dns-direct-fallback-proxy = true` | 禁止 DNS 失败或直连时回退到系统 / 运营商 DNS |
| `udp-policy-not-supported-behaviour` | `REJECT` | 节点不支持 UDP（或未开 UDP 转发）时直接拒绝，禁止静默回退直连导致 WebRTC / UDP 泄露 |
| `bypass-system` | `true` | 允许 iOS 底层系统服务按需旁路，兼顾推送准时与待机续航，不影响浏览器 / App 防泄露 |
| `tun-excluded-routes` | 保留 `10.0.0.0/8`、`100.64.0.0/10`、`192.168.0.0/16`、`172.16.0.0/12`、`224.0.0.0/4` 等 | 配合「包含所有网络 = 关闭 + 强制路由 = 开启」，让局域网、mDNS 组播、LocalDevVPN（`10.7.0.x`）与独立 Tailscale 网段原生直出 |

## 3. Shadowrocket 客户端推荐设置（已真机验证）

模块无法改写 App 客户端设置与 iOS VPN Profile 选项；新设备按以下状态手动核对一次，再开启 iCloud 同步即可。

### 3.1 首页与节点级

| 位置 | 选项 | 建议状态 | 说明 |
|---|---|---|---|
| 首页 | 全局路由 | **配置** | 使基础分流、局域网直连和本模块生效；切「代理」会导致全部局域网直连失效 |
| 节点编辑（`i`） | UDP 转发 | **开启** | 支持 UDP 的节点走代理转发；不支持的由模块 `REJECT` 兜底拦截 |

### 3.2 「设置」页核心网络开关

| 菜单路径 | 选项 | 建议状态 | 原因 |
|---|---|---|---|
| **设置 → 代理** | 代理类型 | **None**（纯 TUN） | 避免暴露本地 HTTP 代理端口，防 App 检测或绕过代理 |
| 设置 → 代理 | 代理共享（启用共享） | **关闭** | 仅需给局域网其他设备共享代理时临时开启 |
| 设置 → 代理 | 兼容模式 | **关闭** | 仅 HomeKit 摄像头局域网串流异常时按需开启 |
| 设置 → 代理 | 前置代理 | **关闭** | 除非刻意使用链式代理 |
| **设置 → UDP** | 转发（启用 UDP 转发） | **开启** | 配合节点正常转发合法 UDP |
| **设置 → UDP** | **禁用 STUN** | **开启（必开）** | **拦截 WebRTC STUN 探测的核心开关，防真实公网 IPv4 / IPv6 泄露** |
| **设置 → 隧道** | **包含所有网络** | **关闭** | 默认关闭；开启后 iOS 会忽略 `tun-excluded-routes` 并阻断 mDNS，导致 UniClipboard / VoidLink / LocalSend 局域网不可用 |
| **设置 → 隧道** | **强制路由** | **开启（必开）** | 与「包含所有网络」互斥，仅在关闭「包含所有网络」后生效；既强制公网流量走 TUN 防绕过泄露，又尊重 `tun-excluded-routes` 放行局域网 |
| **设置 → 隧道** | **包含本地网络** | **关闭** | 配合强制路由显式放行局域网设备互访（Unic / VoidLink / LocalSend / AirDrop） |
| **设置 → 隧道** | **包含 APNs** | **关闭** | 与 `bypass-system = true` 一致：避免推送延迟/漏推、待机耗电增加，以及代理抖动时推送中断 |
| 设置 → 隧道 | 包含蜂窝服务 | **关闭** | 避免影响 VoLTE / 运营商蜂窝基础服务 |
| 设置 → 隧道 | 隐藏 VPN 图标 | **关闭** | 便于随时确认 VPN 在线状态（按个人偏好） |
| **设置 → 按需连接** | **按需连接 / 始终开启** | **关闭** | **必关！** iOS 同一时间仅允许一个 VPN 通道，开启会把 LocalDevVPN 和独立 Tailscale App 踢下线造成互踢死循环 |

### 3.3 「设置」页辅助项

| 菜单路径 | 选项 | 建议状态 | 说明 |
|---|---|---|---|
| 设置 → 延迟测试方法 | 测试方法 | **CONNECT**（或 URL 测试） | 比 TCP Ping 更准确反映节点真实可用性 |
| 设置 → 订阅 | 打开时更新 / 自动后台更新 | **按需开启** | 与防泄露无关 |
| 设置 → 订阅 | 根据 Ping 排序 | **关闭** | 按个人习惯 |
| 设置 → HTTPS 解密 | HTTPS 解密 | **关闭** | 纯防泄露无需 MITM；仅去广告 / 脚本模块需要时再开 |
| 设置 → GeoIP 数据库 | 自动更新 | **开启** | 避免过时 GeoIP 把海外 IP 误判为直连 |
| 设置 → 同步（iCloud） | iCloud 同步 | **开启** | 在多台苹果设备间同步上述 App 开关 |

## 4. 本地 VPN 与局域网兼容说明

- **UniClipboard（Unic） / VoidLink（Apollo） / LocalSend**：依赖「**包含所有网络 = 关闭 + 强制路由 = 开启 + 包含本地网络 = 关闭**」，让 `tun-excluded-routes` 中的 `192.168.0.0/16` 与 mDNS 组播 `224.0.0.0/4` 走物理 Wi-Fi 原生直出，既不经过 VPN 扩展（高码率串流零掉帧、不爆内存），又保持防泄露。VoidLink / Unic 请使用局域网 IPv4（如 `192.168.1.x`）而非公网 IPv6。
- **LocalDevVPN / 独立 Tailscale App**：因 iOS 单 VPN 槽位限制，保持 Shadowrocket「按需连接 / 始终开启 = 关闭」即可自由切换不互踢；本模块保留 `10.0.0.0/8` 与 `100.64.0.0/10` 且不拦截 `fc00::/7`（`fd7a:115c:a1e0::/48` / `fd00::/8`）。
- **如改用 Shadowrocket 内置 Tailscale 模组**：需从 `tun-excluded-routes` 中移除 `100.64.0.0/10`，并注意「禁用 STUN」会使内置 Tailscale 的 P2P 打洞退化为 DERP 中继。

## 5. 验证清单

更新模块并核对开关后，**断开重连 Shadowrocket，划掉浏览器后台彻底重开**，在 **Wi-Fi** 与 **5G（关闭 Wi-Fi）** 下分别核验：

- [ ] `https://browserleaks.com/ip`：IPv4 为代理节点出口；**IPv6 Leak Test** 未检测到 IPv6
- [ ] `https://browserleaks.com/webrtc`：**Public IP Address** 不出现本地运营商 IPv4 / IPv6
- [ ] `https://browserleaks.com/dns`：仅显示代理侧 DNS，无国内运营商 DNS
- [ ] 开启 Shadowrocket 时 UniClipboard 局域网同步、VoidLink 局域网串流正常
- [ ] 切换至 LocalDevVPN / 独立 Tailscale App 正常且不被 Shadowrocket 踢回
