# 首次导入验收

以下为设备端验收项目，静态审计不会替代它们。

- [ ] Wi-Fi 和蜂窝网络分别检查普通网站、代理出口、DNS、IPv6、WebRTC。浏览器完全关闭后重开。对照启用与停用时的结果，考虑浏览器自己的加密 DNS、iCloud 私密转送和节点引导 DNS。
- [ ] LocalSend 能自动发现并双向传输。Unic 能局域网同步，AirPlay、AirDrop 和 Bonjour 打印正常。
- [ ] VoidLink 在家庭 Wi-Fi 用 Windows 内网地址播放，外网按 [独立 Tailscale 流程](Tailscale.md) 手动添加主机。确认退出后可切回 Shadowrocket。
- [ ] SideStore、StikDebug、LocalDevVPN 切换不会被按需连接抢回。
- [ ] 请求日志中 Google 登录走 Google，OpenAI 走 AI，Microsoft 登录走 Microsoft。YouTube 视频走 Media，广告测试域名 ads.youtube.com 命中拒绝。
- [ ] 检查远程规则下载状态、地区候选和倍率分类。Final 跟随 GlobalProxy，Microsoft 和 Apple 默认使用 ⭐ Default · HK，均可手选 DIRECT。
- [ ] 核对 15 个主入口和 15 个同名手选入口。若 Dev 中只有节点，先核对正式配置地址与版本。更新后检查是否仍保留旧的手选项。
- [ ] 在「Dev 手选」更换节点，再让 Dev 使用该组。检查 AI、Google、Game 的独立手选没有变化，最后将 Dev 切回 ⭐ Default · US。
- [ ] 检查 Account、AI、Google 使用 ⭐ Default · Account。确认推荐节点不可用时依次回退，低倍率不进入普通倍率池。重连后核对手动选择。
- [ ] 检查 Emergency 能从 GlobalProxy 手动选择，随后切回 ⭐ Default · US。AI 只有主动选择 AI-Fallback 才启用跨地区故障转移。
- [ ] 检查 Steam 云存储请求走 Game，商店走 Account，国际游戏下载走 Download，国内镜像直连。

## 常见问题

| 症状 | 排查 |
|---|---|
| IP 能连，发现列表为空 | 检查本地网络权限、访客 Wi-Fi、AP 隔离、VLAN 与组播过滤。mDNS 使用 224.0.0.251 和 ff02::fb 的 UDP 5353。LocalSend 默认使用 224.0.0.167 的 UDP 53317，并在 TCP 53317 传输 |
| 局域网串流卡顿 | 核对目标为 LAN IP、包含本地网络关闭、路由排除生效。对照断开 VPN 的表现，检查 Wi-Fi 丢包 |
| 远程连接不通 | 核对独立 VPN、主机在线状态、Tailnet 访问策略、Apollo 服务与本机防火墙。公网地址和 127.0.0.1 都不能替代主机的 Tailnet 地址 |
| 仅蜂窝网络异常 | 检查 IPv6-only、DNS64 和 NAT64。当前限制可能导致不可达，先切回已知可用配置对照，不要把公网前缀全加入排除 |
| 规则组空白 | 核对订阅备注、订阅实际节点名、网络和远程列表下载。测试地区与来源组。API、共享 CDN、正则转通配的边缘匹配以请求日志为准 |
| 跨网音视频或剪贴板失败 | 禁用 STUN 可能影响打洞。先验证本地模式。变更 STUN 设置前评估 WebRTC 地址泄露风险 |
| 误杀 | 记录主机名、入口和策略，确认必要后在广告规则之前加精确例外。不要上传完整访问日志或带凭据的 URL |

参考 [Apple 本地网络权限](https://support.apple.com/en-ie/102229)、[mDNS](https://www.rfc-editor.org/info/rfc6762/)、[LocalSend](https://github.com/localsend/protocol)。
