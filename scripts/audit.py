"""Static checks only. Never query a subscription or connect to a device."""
import fnmatch
import ipaddress
import re


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def check_groups(text):
    from groups import DEFAULTS
    services = "GlobalProxy Account AI Google Dev Download Media Telegram Game Microsoft Apple Final".split()
    selectors = services[:-1] + ["低倍率", "高倍率", "Flybit", "trojanflare", "Final"]
    manual = [name + " 手选" for name in selectors]
    failover = {
        "⭐ Default · US": ["F-美国-03", "F-美国-05", "US-Fallback"],
        "⭐ Default · HK": ["F-香港-04", "F-香港-07", "HK-Fallback"],
        "⭐ Default · Account": ["T-US-02", "T-US-03", "US-Fallback"],
        "⚡ Default · Fast": ["F-香港-21", "HK-Fallback"],
        "💰 Default · Economy": ["T-NL-04", "超低倍率自动", "低倍率自动"],
        "US-Fallback": ["US-T-Auto", "US-F-Auto"],
        "HK-Fallback": ["HK-F-Auto", "HK-T-Auto"],
        "AI-Fallback": ["US-Fallback", "日本自动", "新加坡自动"],
        "Emergency": ["HK-Fallback", "日本自动", "新加坡自动", "台湾自动", "US-Fallback"],
    }
    pins = "F-香港-04 F-香港-07 F-美国-03 F-美国-05 F-香港-21 T-US-02 T-US-03 T-NL-04".split()
    single_source = {"Flybit 手选": "F", "trojanflare 手选": "T", **{k: k[0] for k in pins},
                     "US-T-Auto": "T", "US-F-Auto": "F", "HK-T-Auto": "T", "HK-F-Auto": "F"}
    automatic = "Auto 香港自动 日本自动 台湾自动 新加坡自动 美国自动 US-T-Auto US-F-Auto HK-T-Auto HK-F-Auto".split()
    automatic += pins + ["低倍率自动", "超低倍率自动"]
    private = set(automatic) | set(failover) | {"Final", "Final 手选"}
    graph = {}
    selections = {}
    patterns = {}
    hidden = set()
    for line in text.strip().splitlines():
        name, spec = line.split(" = ")
        require(name not in graph, "duplicate group")
        kind, *items = spec.split(",")
        graph[name] = [x for x in items if "=" not in x]
        opts = dict(x.split("=", 1) for x in items if "=" in x)
        require(len(opts) + len(graph[name]) == len(items), "duplicate option")
        expected = "url-test" if name in automatic else "fallback" if name in failover else "select"
        require(kind == expected, "group type: " + name)
        require(len(set(graph[name])) == len(graph[name]), "duplicate member")
        if name in selectors:
            keys = {"select", "policy-select-name"}
            if name == "Final":
                keys.add("hidden")
            require(set(opts) == keys and opts["select"] == "0",
                    "static selector options: " + name)
            require([x for x in graph[name] if x.endswith(" 手选")] == [name + " 手选"],
                    "manual link: " + name)
        elif kind != "fallback":
            require(opts.get("use") == "true" and "policy-regex-filter" in opts,
                    "subscription filter: " + name)
        if name in failover or (name in single_source and name in automatic):
            require(opts.get("interval") == ("300" if name in ("Emergency", "AI-Fallback") else "120")
                    and opts.get("timeout") == "5"
                    and opts.get("url") == "https://connectivitycheck.gstatic.com/generate_204",
                    "health check: " + name)
        if name in selectors:
            selections[name] = opts.get("policy-select-name")
        else:
            require("policy-select-name" not in opts, "manual or automatic selection pinned")
        if opts.get("use") == "true":
            sources = ({single_source[name] + "-source"} if name in single_source
                       else {"F-source", "T-source"})
            require(set(graph[name]) == sources, "incorrect subscription scope")
            graph[name] = []
        if "policy-regex-filter" in opts:
            patterns[name] = re.compile(opts["policy-regex-filter"])
        if opts.get("hidden") == "1":
            hidden.add(name)
        require((name in private) == (name in hidden), "automatic visibility")
    require(list(graph) == selectors + manual + list(failover) + automatic and hidden == private,
            "group inventory or order")
    done = {"DIRECT"}

    def visit(name, trail):
        if name in done:
            return
        require(name in graph and name not in trail, "unknown group or cycle: " + name)
        for target in graph[name]:
            visit(target, trail | {name})
        done.add(name)

    for name in graph:
        visit(name, set())
    require(selections == DEFAULTS, "selection drift")
    for name, choice in selections.items():
        require(choice in graph and choice in graph[name], "missing default member: " + name)
        require(graph[name][0] == choice, "default order: " + name)
        require(graph[name][-1] == name + " 手选", "manual order: " + name)
        require(not set(pins).intersection(graph[name]), "standalone pin: " + name)
    require("AI" in graph["Google"] and "Google" in graph["Media"], "account links")
    for backup, names in (("US-Fallback", ("GlobalProxy", "Dev", "Media", "Game", "Account", "AI", "Google")),
                          ("HK-Fallback", ("Download", "Telegram", "Microsoft", "Apple"))):
        for name in names:
            require(graph[name][1] == backup, "regional backup: " + name)
    for vendor, code in (("Flybit", "F"), ("trojanflare", "T")):
        require(graph[vendor][:-1] == [f"US-{code}-Auto", f"HK-{code}-Auto"], "supplier scope")
    order = ("US-Fallback HK-Fallback DIRECT 香港自动 美国自动 日本自动 新加坡自动 台湾自动 Auto "
             "Emergency AI-Fallback GlobalProxy AI Google 低倍率 超低倍率自动 低倍率自动 高倍率 Flybit trojanflare").split()
    for name in services:
        options = graph[name][1:-1]
        require(options == [k for k in order if k in options], "candidate order: " + name)
    for name, order in failover.items():
        require(graph[name] == order, "fallback order: " + name)
    for name in services:
        require(("Emergency" in graph[name]) == (name not in ("AI", "Google"))
                and graph[name][0] != "Emergency", "emergency access: " + name)
    for name in services:
        require("高倍率" in graph[name] and graph[name][0] != "高倍率", "high entry: " + name)
    for name in ("Dev", "Download", "Media"):
        require({"低倍率自动", "超低倍率自动"} <= set(graph[name]), "economy entry missing")
    for rate, low, ultra in [("0.1", True, True), ("0.20", True, True),
                             ("0.201", True, False), ("0.6", True, False),
                             ("0.9", True, False), ("1.0", False, False), ("3", False, False)]:
        for label in ("日本 | 11 | *" + rate, "日本-OS-02-流量倍率：" + rate,
                      "日本-OS-2-:" + rate, "日本-FW-JP3-:" + rate,
                      "日本 [T] OS-02 · " + rate + "×"):
            for name, expected in (("低倍率 手选", low), ("低倍率自动", low), ("超低倍率自动", ultra)):
                require(bool(patterns[name].search(label)) == expected, "rate boundary: " + name)
    for name, region in zip(automatic[:6], ("美国", "香港", "日本", "台湾", "新加坡", "美国")):
        for label in (" | 01", "-XX-1-:1.00", " [T] XX-02 · 1×"):
            require(patterns[name].search(region + label), "normal node missing: " + name)
        for label in (" | 01 | *0.2", "-XX-1-:0.7", " [T] XX-02 · 0.5×", "-XX-1-流量倍率：0.2"):
            require(not patterns[name].search(region + label), "low rate in automatic group: " + name)
    for group, option in (("Account", "美国自动"), ("Telegram", "新加坡自动"), ("Game", "香港自动")):
        require(option in graph[group], "missing automatic option: " + group)
    require(not patterns["AI 手选"].search("香港 | 02") and patterns["AI 手选"].search("美国 | 03"),
            "AI regions")
    require(not patterns["Telegram 手选"].search("美国 | 03"), "Telegram regions")
    five = {"香港", "日本", "台湾", "新加坡", "美国"}
    regions = {"AI": {"美国", "日本", "新加坡"}, "Google": {"美国", "日本", "新加坡"},
               "Telegram": {"香港", "日本", "新加坡"}, "Apple": five, "Microsoft": five}
    for service in services:
        pattern = patterns[service + " 手选"]
        allowed = regions.get(service)
        for region in sorted(five | {"荷兰"}):
            for label in (region + " | 01", region + "-XX-1-:1"):
                require(bool(pattern.search(label)) == (allowed is None or region in allowed),
                        "manual region: " + service)
    for name, pattern in patterns.items():
        require(not pattern.search("日本 | 订阅剩余 | *0.2"), "status included")
        for label in ("日本 | 21 | 高倍率 *3", "日本-OS-2-:1.01", "日本 [T] OS-02 · 3×",
                      "日本-OS-2-流量倍率：2", "日本 | 11 | *10.0"):
            allowed = name in manual and name != "低倍率 手选"
            require(bool(pattern.search(label)) == allowed, "high rate policy: " + name)
    require(not patterns["高倍率 手选"].search("美国-US-2-:1.00"), "normal rate in high group")
    for name, label in zip(pins, ("香港 | 04", "香港 | 07", "美国 | 03", "美国 | 05",
                                  "香港 | 21 | 高倍率 *3", "美国-US-2-:1", "美国-US-3-:1", "荷兰-NL-4-:0.1")):
        require([k for k in pins if patterns[k].search(label)] == [name], "pin binding: " + name)
    return set(services)


def validate(profile, ad, direct, lock):
    from build import PROVIDERS, SHARED, game_rules, provider_url, voice_rules
    require(re.findall(r"^\[.+\]$", profile, re.M) ==
            ["[General]", "[Proxy Group]", "[Rule]", "[Host]"], "unexpected section")
    require(not re.search(r"(?im)^(bypass-tun|include|script|proxy-provider|update-url)\s*=", profile),
            "unsafe setting")
    general, rest = profile.split("[Proxy Group]")
    lines = [s for s in general.splitlines() if s and not s.startswith(("#", "["))]
    opts = dict(line.split(" = ", 1) for line in lines)
    require(len(lines) == len(opts) and opts["ipv6"] == "true" and
            opts["dns-fallback-system"] == opts["dns-direct-system"] == "false" and
            opts["udp-policy-not-supported-behaviour"] == "REJECT", "DNS/UDP policy")
    require(all(s.endswith("#proxy") for s in opts["dns-server"].split(", ")), "DoH route")
    bypass = {ipaddress.ip_network(x) for x in opts["tun-excluded-routes"].split(", ")}
    for block in ("2000::/3", "64:ff9b::/96"):
        require(not any(x.overlaps(ipaddress.ip_network(block)) for x in bypass if x.version == 6)
                and f"IP-CIDR6,{block},REJECT,no-resolve" in profile, "IPv6 exclusion conflict")
    for ip in ("127.0.0.1", "::1", "10.7.0.1", "100.64.0.1", "fd7a:115c:a1e0::1",
               "192.168.1.1", "172.16.0.1", "169.254.1.1", "224.0.0.251", "224.0.0.167",
               "239.255.255.250", "255.255.255.255", "ff02::fb", "fe80::1"):
        require(any(ipaddress.ip_address(ip) in x for x in bypass), "missing bypass: " + ip)
    group_text, tail = rest.split("[Rule]")
    targets = check_groups(group_text) | {"DIRECT", "REJECT"}
    rows = [x for x in tail.split("[Host]")[0].splitlines() if x and not x.startswith("#")]
    require(all(not parts[1].startswith(("login.", "auth.", "accounts.", "oauth2."))
                for row in rows if (parts := row.split(","))[-1] == "Media"), "media login")
    require(rows[-1] == "FINAL,Final" and sum(x.startswith("FINAL,") for x in rows) == 1, "final")
    require(55000 <= len(ad) <= 100000 and 200 <= len(direct) <= 400, "unexpected upstream size")
    require(all(re.fullmatch(r"DOMAIN-SUFFIX,[a-zA-Z0-9_.-]+\.[a-zA-Z0-9_-]+,REJECT", x)
                or re.fullmatch(r"IP-CIDR,[0-9./]+,REJECT,no-resolve", x) for x in ad), "ad injection")
    require(all(re.fullmatch(r"DOMAIN-SUFFIX,[a-z0-9_.-]+\.[a-z0-9_-]+,DIRECT", x)
                for x in direct), "direct injection")
    for row in direct:
        domain = row.split(",")[1]
        require(domain not in SHARED and domain not in {"co.uk", "com.cn", "com.au", "co.jp", "com.hk", "com.tw",
                               "amazonaws.com", "cloudfront.net", "akamaiedge.net",
                               "github.io", "appspot.com", "pages.dev"}, "unsafe direct scope")
    require(set(lock["providers"]) == set(PROVIDERS), "invalid provider inventory")
    for record in [lock["john"], *lock["providers"].values()]:
        require(re.fullmatch("[a-f0-9]{40}", record["sha"]) and
                re.fullmatch("[a-f0-9]{64}", record["digest"]), "bad source lock")
    urls = {provider_url(n, lock["providers"][n]["sha"]) for n in PROVIDERS if n != "Game"}
    voice = voice_rules(lock["voice"])
    game = game_rules(lock)
    vi, gi = rows.index(voice[0]), rows.index(game[0])
    require(rows[vi:vi + len(voice)] == voice and vi == rows.index(ad[-1]) + 1, "Voice policy")
    require(rows[gi:gi + len(game)] == game, "filtered Game policy")
    require(vi + len(voice) <= gi, "Voice priority")
    exact, suffix, wild = {}, {}, []
    for index, row in enumerate(rows[:-1]):
        if vi <= index < vi + len(voice):
            continue  # Exact, validated compound rules above.
        kind, value, target, *flags = row.split(",")
        require(target in targets and flags in ([], ["no-resolve"]), "invalid rule target")
        if kind == "RULE-SET":
            require(value in urls, "unknown remote")
            urls.remove(value)
        elif kind in ("IP-CIDR", "IP-CIDR6"):
            net = ipaddress.ip_network(value, strict=False)
            if target == "REJECT" and net.version == 4:
                require(net.is_global and net.prefixlen >= 16, "unsafe IP block")
        elif kind == "DOMAIN-KEYWORD":
            require(gi <= index < gi + len(game) and target == "Game", "unexpected keyword")
        elif kind == "DOMAIN-WILDCARD":
            wild.append((index, value, target))
        elif kind in ("DOMAIN", "DOMAIN-SUFFIX"):
            require(re.fullmatch(r"[A-Za-z0-9._-]+", value), "invalid hostname")
            parts = value.lower().split(".")
            for j in range(len(parts)):
                parent = ".".join(parts[j:])
                if parent in suffix:
                    require(suffix[parent][1] == target, "shadowed: " + value)
            table = suffix if kind == "DOMAIN-SUFFIX" else exact
            require(value not in table or table[value][1] == target, "conflicting domain")
            table.setdefault(value, (index, target))
        else:
            require(row == "GEOIP,CN,DIRECT", "unexpected rule type")
    require(not urls, "missing provider")
    remote = {line.split("/")[-1].split(".list")[0]: i for i, line in enumerate(rows)
              if line.startswith("RULE-SET,")}
    remote["Game"] = gi
    require(rows[remote["GameDownloadCN"]].endswith(",DIRECT")
            and rows[remote["GameDownload"]].endswith(",Download"), "game download target")
    require(rows.index("DOMAIN,dl.steam.ksyna.com,DIRECT") < remote["GameDownloadCN"]
            < rows.index("DOMAIN,steampipe.akamaized.net,Download")
            < rows.index("DOMAIN-SUFFIX,steamcontent.com,Download") < remote["GameDownload"]
            < rows.index("DOMAIN-SUFFIX,cm.steampowered.com,Account")
            < rows.index("DOMAIN-SUFFIX,steampowered.com,Account")
            < rows.index("DOMAIN-SUFFIX,xboxlive.com,Game") < remote["Steam"]
            and remote["GameDownload"] < rows.index("DOMAIN-SUFFIX,microsoft.com,Microsoft"),
            "game download priority")
    require("SteamCN" not in remote and remote["Steam"] < remote["Game"] < remote["Microsoft"]
            and remote["Xbox"] < remote["Game"] and remote["AppleNews"] < remote["Apple"]
            and remote["YouTube"] < remote["Google"], "provider order")
    require(rows.index("DOMAIN-SUFFIX,steamcontent.com,Download") < remote["Steam"]
            and rows.index("DOMAIN-SUFFIX,googlevideo.com,Media") < remote["YouTube"]
            and rows.index("DOMAIN,login.live.com,Microsoft") < remote["Game"], "service priority")
    cloud = [(i, pat, k) for i, pat, k in wild if pat.startswith(("steamcloud", "steamugc"))]
    require(len(cloud) == 8 and all(i < remote["GameDownloadCN"] and k == "Game"
                                   for i, _, k in cloud), "Steam Cloud priority")
    # Explicit local routing probes; no claims about rules inside external lists.
    for host, want in {
        "r.openai.com": "AI", "gvt2.com": "Google", "sora.com": "AI",
        "cdn.openaimerge.com": "AI", "forms.gle": "Google", "www.primevideo.com": "Media",
        "itunes.apple.com.edgesuite.net": "Apple", "transfer.xethub.hf.co": "Download",
        "paypal.com": "Account", "js.stripe.com": "Account", "wise.com": "Account",
        "www.amazon.com": "Account", "linkedin.com": "Account", "discord.com": "Account",
        "cdn.discordapp.com": "Media", "id.twitch.tv": "Account", "www.twitch.tv": "Media",
        "challenges.cloudflare.com": "Account", "auth0.openai.com": "AI", "setup.workos.com": "Account",
        "printer.local": "DIRECT", "auth.openai.com": "AI", "accounts.google.com": "Google",
        "login.live.com": "Microsoft", "auth.xboxlive.com": "Microsoft",
        "ads.youtube.com": "REJECT", "beacon.netflix.com": "REJECT",
        "i.ytimg.com": "Media", "www.youtube.com": "Google", "r1.googlevideo.com": "Media", "raw.githubusercontent.com": "Dev",
        "repo.maven.apache.org": "Dev", "cdn-msp3.18comic.org": "Media", "i2.nhentai.net": "Media",
        "18comic.org": "Media", "api.jmapiproxy123.cc": "Media", "jmapiproxy123.cc": "Media",
        "e-hentai.org": "Media", "forums.exhentai.org": "Media", "nhentai.net": "Media",
        "api.mangadex.org": "Media", "www.webtoons.com": "Media", "comic.naver.com": "Media",
        "api.picacomic.com": "Media", "storage-b.diwodiwo.xyz": "Media",
        "accounts.pixiv.net": "Account", "imp.pixiv.net": "REJECT", "i.pximg.net": "Media",
        "mangacopy.com": "Media", "api.mangacopy.com": "Media", "www.copymanga.tv": "Media",
        "www.manhuagui.com": "Media", "s2.baozicdn.com": "Media", "www.baozimh.com": "Media",
        "komiic.com": "Media", "www.colamanga.com": "Media", "www.mangabz.com": "Media",
        "release-assets.githubusercontent.com": "Download", "cdn-lfs.hf.co": "Download",
        "production.cloudflare.docker.com": "Download", "files.pythonhosted.org": "Download",
        "client-update.akamai.steamstatic.com": "Download",
        "steampipe.akamaized.net": "Download", "steampipe-kr.akamaized.net": "Download",
        "steampipe-partner.akamaized.net": "Download", "steam.apac.qtlglb.com": "Download",
        "steam.cdn.on.net": "Download", "steam.cdn.orcon.net.nz": "Download",
        "steam.cdn.slingshot.co.nz": "Download", "steam.cdn.webra.ru": "Download",
        "alibaba.cdn.steampipe.steamcontent.com": "DIRECT", "api.steampowered.com": "Account",
        "store.steampowered.com": "Account", "steamcommunity.com": "Account",
        "steamcloud-hkg.oss-accelerate.aliyuncs.com": "Game",
        "steamcloud-sgp.oss-accelerate.aliyuncs.com": "Game",
        "steamcloud-sg.s3.dualstack.ap-southeast-1.amazonaws.com": "Game",
        "steamcloud-us-west3.s3.dualstack.us-west-2.amazonaws.com": "Game",
        "steamcloud-us-west1.storage.googleapis.com": "Game",
        "steamcloudquincy.blob.core.windows.net": "Game",
        "steamclouduseast2.blob.core.windows.net": "Game",
        "steamugcquincy.blob.core.windows.net": "Game",
        "steamconnecttest.com": "Game",
        "cm.steampowered.com": "Account", "steamserver.net": "Game",
        "steamstatic.com": "GlobalProxy", "steamusercontent.com": "GlobalProxy",
        "steambroadcast.akamaized.net": "Download", "steamvideo-a.akamaihd.net": "Download",
        "steamcontent.com": "Download", "dl.steam.ksyna.com": "DIRECT", "t.me": "Telegram",
        "news-client-search.apple.com": "GlobalProxy", "appleid.apple.com": "Apple",
    }.items():
        parts = host.split(".")
        matches = [suffix[d] for i in range(len(parts)) if (d := ".".join(parts[i:])) in suffix]
        if host in exact:
            matches.append(exact[host])
        matches.extend((i, k) for i, pat, k in wild if fnmatch.fnmatchcase(host, pat))
        require(matches and min(matches)[1] == want, "route regression: " + host)
    require(rows.index("DOMAIN,accounts.google.com,Google") < rows.index(ad[0])
            < rows.index("DOMAIN-SUFFIX,youtube.com,Google") < rows.index(direct[0]), "order")
    groups = group_text.strip().splitlines()
    hidden = sum("hidden=1" in line.split(",") for line in groups)
    print(f"OK: {len(rows)} rules, {len(groups)-hidden} visible + {hidden} hidden groups, standalone Tailscale")


if __name__ == "__main__":
    import json
    from build import read, render
    ads = read("generated/Advertising.list").splitlines()
    top = read("generated/Top500Direct.list").splitlines()
    sources = json.loads(read("generated/sources.json"))
    config = read("Heaven.conf")
    require(config == render(ads, top, sources), "generated profile drift")
    validate(config, ads, top, sources)
