# 独立 Tailscale App

本配置不启用 Shadowrocket 内置 Tailscale，不使用出口节点。只在受信任的网络对指定设备开放服务，不需要在公网路由器做 Apollo 端口映射。

## 家中 Wi-Fi

1. Windows 启动 ApolloService。已使用 Heaven 的机器可运行既有的 Heaven Remote On 任务，它也会启动 Tailscale。
2. 手机保持 Shadowrocket 配置模式，独立 Tailscale 关闭。VoidLink 添加 Windows 的局域网 IPv4，建议在路由器保留 DHCP 租约。
3. 使用高码率播放，核对本地目标走 Wi-Fi，机场没有相应流量增长。LAN 在业务分流前旁路，不依赖 Game 或 Media。

## 外网

1. 确认主机在线且已启动 Apollo 与 Tailscale。手机断开 Shadowrocket，再连接独立 Tailscale。此时 Shadowrocket 的代理、广告和防泄露规则不运行。
2. VoidLink 手动添加主机的 Tailscale IPv4，或使用 Tailscale 解析的 MagicDNS 全名。不要依赖跨 Tailnet 自动发现。若客户端支持，可分别保存 LAN 与 TS 入口。
3. 主机端查看 `tailscale status`，用 `tailscale ping <手机设备名>` 验证路径。Direct 优先。若长期使用 DERP，检查网络 UDP 可达性、NAT 和防火墙，再按网络情况降低码率。参考 [Tailscale 官方排障](https://tailscale.com/docs/reference/troubleshooting/network-configuration/derp-routing)。
4. 用完断开 Tailscale，再开启 Shadowrocket。关闭主机远程服务前确认没有依赖它的管理连接。

100.64.0.0/10 与 fd7a:115c:a1e0::/48 的旁路不会建立隧道。后者由 fc00::/7 覆盖。切换到独立 LocalDevVPN 时同样先断开其他 VPN，完成 SideStore 或 JIT 操作后切回。不要同时开启多个按需连接策略。
