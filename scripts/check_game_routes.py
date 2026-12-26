"""Compare public CVR and Shadowrocket game rules. No subscriptions or client state."""
import argparse
import json
from pathlib import Path
import sys

from audit import require
from build import digest, fetch, provider_url, read, rules


def check(heaven, online):
    sys.path.insert(0, str(heaven / "bin"))
    from heaven_ops import cvr_config as cvr

    canon = heaven / cvr.CANON_REL
    plan = cvr._routing_plan(canon)
    base = json.loads(cvr._render('{{ include (env "BASE") | fromYaml | toJson }}',
                                  BASE=canon / "profiles/Merge.yaml"))
    desktop = [r for row in base["rules"] for r in plan["changes"].get(row, [row])]
    mobile = read("Heaven.conf").split("[Rule]")[1].split("[Host]")[0].splitlines()
    lock = json.loads(read("generated/sources.json"))["providers"]
    explicit = rules("GameMirrors") + rules("SteamCDN")
    for rows in (desktop, mobile):
        require([r for r in rows if r in explicit] == explicit, "local CDN list mismatch")

    services = rules("SteamServices")
    for rows, proxy in ((desktop, "Proxy"), (mobile, "GlobalProxy")):
        expected = [r.replace(",GlobalProxy", "," + proxy) for r in services]
        require([r for r in rows if r in expected] == expected, "Steam service drift")
    account = rules("Account") + [r for r in services if r.endswith(",Account")]
    for rows in (desktop, mobile):
        require([r for r in rows if r.endswith(",Account") and r.startswith(("DOMAIN,", "DOMAIN-SUFFIX,"))
                 and r != "DOMAIN,challenges.cloudflare.com,Account"] == account, "Account route drift")
    # Compare the explicit exceptions before considering independently updated feeds.
    for rows, proxy in ((desktop, "Proxy"), (mobile, "GlobalProxy")):
        for host, want in {
            "claude.com": "AI", "sora.com": "AI", "oaistatsig.com": "AI",
            "r.openai.com": "AI", "gvt2.com": "Google", "forms.gle": "Google",
            "githubcopilot.com": "Dev", "gemini.google.com": "Google",
            "nflximg.com": "Media", "primevideo.com": "Media", "disneyplus.com": "Media",
            "apple.news": proxy, "news-events.apple.com": proxy, "challenges.cloudflare.com": "Account",
            "accounts.pixiv.net": "Account", "www.pixiv.net": "Media",
            "id.twitch.tv": "Account", "www.twitch.tv": "Media",
            "auth0.openai.com": "AI", "login.live.com": "Microsoft", "cdn.discordapp.com": "Media",
            "itunes.apple.com.edgesuite.net": "Apple", "www-cdn.icloud.com.akadns.net": "Apple",
            "transfer.xethub.hf.co": "Download", "www.ieee.org": "DIRECT",
        }.items():
            hits = (r.split(",") for r in rows if r.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")))
            first = next((target for kind, domain, target in hits
                          if host == domain or (kind == "DOMAIN-SUFFIX" and host.endswith("." + domain))), None)
            require(first == want, f"{host}: {first} instead of {want}")
    print("OK: explicit service routes")

    lists = {}
    for name, key, target in (("GameDownloadCN", "bm-game-download-cn", "DIRECT"),
                              ("GameDownload", "bm-game-download", "Download")):
        url = provider_url(name, lock[name]["sha"])
        for rows, ref in ((desktop, key), (mobile, url)):
            pos = rows.index(f"RULE-SET,{ref},{target}")
            require(pos < rows.index("DOMAIN-SUFFIX,cm.steampowered.com,Account"), "game shadow")
            if target == "Download":
                require(rows.index("DOMAIN-SUFFIX,steamcontent.com,Download") < pos, "SteamPipe priority")
        if online:
            data = fetch(url)
            require(digest(data) == lock[name]["digest"], "locked provider digest drift")
            sr = {s.strip() for s in data.decode("utf-8-sig").splitlines() if s and not s.startswith("#")}
            raw = fetch(plan["providers"][key]["url"]).decode("utf-8-sig")
            pc = {s.strip()[2:] for s in raw.splitlines() if s.strip().startswith("- ")}
            require(sr == pc and len(sr) == lock[name]["count"], f"{name} drift: {sorted(sr ^ pc)}")
            lists[key] = lists[url] = sr
            print(name, len(sr), "identical entries")

    require("SteamCN" not in lock and "bm-steam-cn" not in plan["providers"], "broad SteamCN direct")
    key = "bm-steam"
    url = provider_url("Steam", lock["Steam"]["sha"])
    if online:
        data = fetch(url)
        require(digest(data) == lock["Steam"]["digest"], "locked provider digest drift")
        raw = fetch(plan["providers"][key]["url"]).decode("utf-8-sig")
        mobile_rows = data.decode("utf-8-sig").splitlines()
        desktop_rows = [x.strip()[2:].strip("'\"") for x in raw.splitlines() if x.strip().startswith("- ")]
        for ref, lines in ((key, desktop_rows), (url, mobile_rows)):
            lists[ref] = {x for x in lines if x.startswith(("DOMAIN,", "DOMAIN-SUFFIX,", "DOMAIN-KEYWORD,"))}
            require("DOMAIN-SUFFIX,steamstatic.com" in lists[ref], "review Steam suffix coverage")
    else:
        lists[key] = lists[url] = {"DOMAIN-SUFFIX,steamstatic.com", "DOMAIN-SUFFIX,steampowered.com"}

    def matches(host, spec):
        kind, value, *_ = spec.split(",")
        if kind == "DOMAIN-KEYWORD":
            return value in host
        return host == value or (kind == "DOMAIN-SUFFIX" and host.endswith("." + value))

    cases = {r.split(",")[1]: r.split(",")[2] for r in explicit}
    steam = {
        "client-update.akamai.steamstatic.com": "Download",
        "avatars.fastly.steamstatic.com": "Proxy",
        "shared.fastly.steamstatic.com": "Proxy",
        "cdn.cloudflare.steamstatic.com": "Proxy",
        "store.steampowered.com": "Account",
        "api.steampowered.com": "Account",
        "login.steampowered.com": "Account",
        "checkout.steampowered.com": "Account",
        "help.steampowered.com": "Account",
        "test.cm.steampowered.com": "Account",
        "steamcommunity.com": "Account",
        "s.team": "Account",
        "test.steamserver.net": "Game",
        "test.steamusercontent.com": "Proxy",
        "steamuserimages-a.akamaihd.net": "Proxy",
        "steambroadcast.akamaized.net": "Download",
        "steamvideo-a.akamaihd.net": "Download",
        "cache8-dfw2.steamcontent.com": "Download",
    }
    for host, want in steam.items():
        require(cases.setdefault(host, want) == want, "Steam route conflict: " + host)
    for rows in (desktop, mobile):
        require("DOMAIN,client-update.akamai.steamstatic.com,Download" in rows, "missing client update rule")
        require("DOMAIN-SUFFIX,steamstatic.com,Download" not in rows, "overbroad Steam download rule")
    # Ubisoft lists the same mainland host in both feeds. Domestic priority wins.
    overlap = lists.get("bm-game-download-cn", set()) & lists.get("bm-game-download", set())
    if online:
        require(overlap == {"DOMAIN,uplaypc-s-ubisoft.cdn.ubionline.com.cn"},
                f"review changed download overlap: {sorted(overlap)}")
    for ref, target in (("bm-game-download-cn", "DIRECT"), ("bm-game-download", "Download")):
        for spec in lists.get(ref, ()):
            kind, host = spec.split(",")
            require(kind in {"DOMAIN", "DOMAIN-SUFFIX"}, "review new download rule type")
            expected = "DIRECT" if spec in overlap else target
            require(cases.setdefault(host, expected) == expected, "download conflict: " + host)
            if kind == "DOMAIN-SUFFIX":
                cases["probe." + host] = target
    for rows, proxy in ((desktop, "Proxy"), (mobile, "GlobalProxy")):
        pending = {h: proxy if t == "Proxy" else t for h, t in cases.items()}
        for row in rows:
            if not pending:
                break
            if not row.startswith(("DOMAIN,", "DOMAIN-SUFFIX,", "RULE-SET,")):
                continue
            kind, ref, target, *_ = row.split(",")
            if kind == "RULE-SET":
                candidates = lists.get(ref, ())
            else:
                if kind == "DOMAIN" and ref not in pending:
                    continue
                candidates = (kind + "," + ref,)
            for host in list(pending):
                if any(matches(host, rule) for rule in candidates):
                    require(pending.pop(host) == target, f"{host} shadowed by {row}")
        require(not pending, f"uncovered hosts: {sorted(pending)}")
    print("OK: matching Steam and game download routes for", len(cases), "hosts")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("heaven", type=Path, help="trusted Heaven checkout")
    parser.add_argument("--online", action="store_true", help="check public Steam and game download lists")
    args = parser.parse_args()
    check(args.heaven.resolve(), args.online)
