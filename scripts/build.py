"""Build a credential-free Shadowrocket profile. Requires Python 3.10+."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor

from groups import groups

ROOT = Path(__file__).resolve().parents[1]
RAW = "https://raw.githubusercontent.com/"
JOHN = "Johnshall/Shadowrocket-ADBlock-Rules-Forever"
BM = "blackmatrix7/ios_rule_script"
SOURCE = "sr_top500_whitelist_ad.conf"
# Explicit inline exceptions must precede any provider that could claim them.
ORDER = [
    "Account", "Telegram", "AI", "SteamCloud", "Google", "Download", "Dev", "Media",
    "GameMirrors", ("GameDownloadCN", "DIRECT"), "SteamCDN", ("GameDownload", "Download"),
    "SteamServices", "Game", "Apple", "Microsoft", "Extra",
    ("Telegram", "Telegram"), ("GitHub", "Dev"), ("Docker", "Dev"),
    ("Steam", "Game"), ("Xbox", "Game"), ("Game", "Game"),
    ("OneDrive", "Microsoft"), ("Bing", "Microsoft"), ("Microsoft", "Microsoft"),
    ("AppleNews", "GlobalProxy"), ("iCloud", "Apple"), ("Apple", "Apple"),
    ("YouTube", "Google"), ("Google", "Google"),
]
PROVIDERS = [item[0] for item in ORDER if isinstance(item, tuple)]


def fetch(url):
    return subprocess.check_output(["curl", "-fsS", "--max-time", "30", "--max-filesize",
                                    "10000000", url], timeout=35)


def revision(repo, branch):
    sha = json.loads(fetch(f"https://api.github.com/repos/{repo}/commits/{branch}"))["sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("unexpected Git revision")
    return sha


def provider_url(name, sha):
    folder = "Game/" if name in {"GameDownload", "GameDownloadCN"} else ""
    return f"{RAW}{BM}/{sha}/rule/Shadowrocket/{folder}{name}/{name}.list"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(name):
    return (ROOT / name).read_text(encoding="utf-8-sig")


def rules(name):
    return [s.strip() for s in read("rules/" + name + ".list").splitlines()
            if s.strip() and not s.startswith("#")]


VOICE_URL = "https://openai.com/chatgpt-voice.json"
SHARED = {"ea.com", "playstation.com", "cloudflare.com", "netlify.app", "amazonaws.com", "cloudfront.net",
          "github.io", "appspot.com", "pages.dev", "akamaiedge.net"}
BLOCKED_GAME = ipaddress.ip_network("35.192.0.0/12")


def voice_rules(prefixes):
    if not 400 <= len(prefixes) <= 5000 or len(set(prefixes)) != len(prefixes):
        raise ValueError("invalid Voice inventory")
    result = []
    for value in prefixes:
        net = ipaddress.IPv4Network(value)
        if str(net) != value or net.prefixlen != 32 or not net.is_global or net.is_multicast:
            raise ValueError("invalid Voice prefix")
        for proto, port in (("UDP", 3478), ("TCP", 443)):
            result.append(f"AND,((PROTOCOL,{proto}),(DST-PORT,{port}),(IP-CIDR,{net})),AI,no-resolve")
    return result


def game_rules(lock):
    source = "".join(lock["game_source"])
    record = lock["providers"]["Game"]
    if digest(source.encode()) != record["digest"]:
        raise ValueError("game source digest mismatch")
    owned = {row.split(",")[1] for row in rules("SteamServices")}
    owned.update({"xz.pphimalayanrt.com", "login.live.com", "ea.tt.omtrdc.net", "steamcontent.com"})
    result = []
    count = 0
    for line in source.lstrip("\ufeff").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        count += 1
        if re.fullmatch(r"IP-CIDR,[0-9./]+,no-resolve", line):
            net = ipaddress.IPv4Network(line.split(",")[1])
            if net.overlaps(BLOCKED_GAME):
                continue
            if net.prefixlen < 16 or not net.is_global or net.is_multicast:
                raise ValueError("review game network")
            result.append(f"IP-CIDR,{net},Game,no-resolve")
        elif re.fullmatch(r"DOMAIN(?:-SUFFIX|-KEYWORD)?,[a-zA-Z0-9._-]{3,}", line):
            # Already owned by regional mirrors, account login, ads or SteamPipe.
            if line.split(",")[1] not in owned:
                result.append(line + ",Game")
        else:
            raise ValueError("review game syntax")
    if count != record["count"] or not result:
        raise ValueError("game source count mismatch")
    return result


def extract(text):
    if text.count("# top500 direct list update time:") != 1:
        raise ValueError("Top500 section changed")
    ad, direct = [], []
    for line in text.split("[Rule]", 1)[1].split("[URL Rewrite]", 1)[0].splitlines():
        if line.lower().endswith(",reject"):
            kind, value, _ = line.split(",")
            ad.append(f"{kind},{value},REJECT" + (",no-resolve" if kind == "IP-CIDR" else ""))
    tail = text.split("# top500 direct list update time:", 1)[1].split("DOMAIN-SUFFIX,cn,DIRECT", 1)[0]
    explicit = [x.split(",")[1].lower() for name in ORDER if isinstance(name, str)
                for x in rules(name) if x.startswith("DOMAIN-SUFFIX,")]
    # Don't restore stale direct exceptions already assigned by the explicit policy.
    for line in tail.splitlines()[1:]:
        if not line or line.startswith("#"):
            continue
        if not re.fullmatch(r"DOMAIN-SUFFIX,[a-zA-Z0-9._-]+,Direct", line):
            raise ValueError("unknown Top500 line")
        domain = line.split(",")[1].lower()
        if domain not in SHARED and not any(domain == x or domain.endswith("." + x) for x in explicit):
            direct.append(f"DOMAIN-SUFFIX,{domain},DIRECT")
    return ad, direct


def upstream(old):
    john = revision(JOHN, "release")
    bm = revision(BM, "master")
    raw = fetch(f"{RAW}{JOHN}/{john}/{SOURCE}")
    ad, direct = extract(raw.decode("utf-8-sig"))
    lock = {"john": {"sha": john, "digest": digest(raw)}, "providers": {}}
    if old and all(lines == read(f"generated/{name}.list").splitlines()
                   for name, lines in [("Advertising", ad), ("Top500Direct", direct)]):
        lock["john"] = old["john"]

    def check(name):
        data = fetch(provider_url(name, bm))
        rows = [s.strip() for s in data.decode("utf-8-sig").splitlines()
                if s.strip() and not s.startswith("#")]
        if not rows or not all(re.fullmatch(
                r"(?:DOMAIN(?:-SUFFIX|-KEYWORD)?|IP-CIDR6?|IP-ASN|USER-AGENT),[^,\r\n]+(?:,no-resolve)?", r)
                for r in rows):
            raise ValueError(f"invalid external rule set: {name}")
        for row in rows:
            kind, value, *_ = row.split(",")
            if kind.startswith("IP-CIDR"):
                net = ipaddress.ip_network(value, strict=False)
                if net.prefixlen < 8 or net.is_multicast or net.is_loopback:
                    raise ValueError(f"unsafe network in {name}")
            elif kind.startswith("DOMAIN") and (len(value) < 3 or value.lower() in
                    {"com", "net", "org", "local", "lan", "home.arpa", "internal"}):
                raise ValueError(f"unsafe domain in {name}")
        if name == "Game":
            lock["game_source"] = data.decode().splitlines(keepends=True)
        prev = old.get("providers", {}).get(name, {})
        record = {"sha": bm, "digest": digest(data), "count": len(rows)}
        if prev and len(rows) < prev["count"] * .75:
            raise ValueError(f"unexpected shrink: {name}")
        return name, prev if prev.get("digest") == record["digest"] else record

    with ThreadPoolExecutor(4) as pool:
        lock["providers"] = dict(pool.map(check, PROVIDERS))
    voice = json.loads(fetch(VOICE_URL))
    lock["voice"] = [r["ipv4Prefix"] for r in voice["prefixes"]]
    if len(lock["voice"]) < len(old.get("voice", [])) * .75:
        raise ValueError("Voice feed shrank")
    return ad, direct, lock


def render(ad, direct, lock):
    module = read("DNS-AntiLeak.sgmodule")
    general, rest = module[module.index("[General]"):].split("[Rule]")
    local, host = rest.split("[Host]")
    header = [
        "# Heaven for Shadowrocket | standalone Tailscale app | no MITM",
        "# Generated by scripts/build.py. Subscription remarks: F-source and T-source.",
        "# Adapted Johnshall / Moshel lists under CC BY-SA 4.0; filtered and reordered.",
        "# https://creativecommons.org/licenses/by-sa/4.0/",
        f"# https://github.com/{JOHN}/blob/{lock['john']['sha']}/{SOURCE}",
        "# blackmatrix7/ios_rule_script: Game filtered here, other providers linked.",
        f"# {provider_url('Game', lock['providers']['Game']['sha'])}",
        f"# ChatGPT Voice: {VOICE_URL}",
        general.strip(), "", "[Proxy Group]", *groups(), "", "[Rule]", local.strip(),
        "# Authentication", *rules("Authentication"), "# ServiceAccess", *rules("ServiceAccess"),
        "# Advertising", *ad, "# Voice", *voice_rules(lock["voice"]),
    ]
    for item in ORDER:
        if isinstance(item, str):
            header.extend(["# " + item, *rules(item)])
        else:
            name, target = item
            if name == "Game":
                header.extend(["# FilteredGame", *game_rules(lock)])
                continue
            url = provider_url(name, lock["providers"][name]["sha"])
            header.append(f"RULE-SET,{url},{target}")
    header.extend(["# Top500Direct", *direct, "DOMAIN-SUFFIX,cn,DIRECT",
                   "GEOIP,CN,DIRECT", "FINAL,Final", "", "[Host]", host.strip(), ""])
    return "\n".join(header)


def main():
    from audit import validate
    parser = argparse.ArgumentParser()
    parser.add_argument("--update", action="store_true", help="check public sources")
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    meta = "generated/sources.json"
    lock = json.loads(read(meta)) if (ROOT / meta).exists() else {}
    if args.update:
        ad, direct, lock = upstream(lock)
    else:
        ad = read("generated/Advertising.list").splitlines()
        direct = read("generated/Top500Direct.list").splitlines()
    if args.update and (ROOT / "generated/Advertising.list").exists():
        previous = len(read("generated/Advertising.list").splitlines())
        if abs(len(ad) - previous) > previous * .10:
            raise ValueError("review advertising changes above ten percent")
    profile = render(ad, direct, lock)
    validate(profile, ad, direct, lock)
    results = {"generated/Advertising.list": "\n".join(ad) + "\n",
               "generated/Top500Direct.list": "\n".join(direct) + "\n",
               meta: json.dumps(lock, sort_keys=True, indent=2) + "\n", "Heaven.conf": profile}
    changed = [name for name, data in results.items()
               if not (ROOT / name).exists() or read(name) != data]
    print(f"ads={len(ad)} direct={len(direct)} providers={len(PROVIDERS)} changed={changed}")
    if args.check:
        if changed:
            raise SystemExit("generated files are stale")
        return
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        for name in changed:
            (Path(tmp) / Path(name).name).write_bytes(results[name].encode())
        for name in changed:
            (Path(tmp) / Path(name).name).replace(ROOT / name)


if __name__ == "__main__":
    main()
