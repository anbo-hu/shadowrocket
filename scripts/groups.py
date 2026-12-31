"""Shadowrocket groups. F and T are local subscription remarks, never URLs."""
REGIONS = ["香港", "日本", "台湾", "新加坡", "美国"]
AUTO = [r + "自动" for r in REGIONS]
STATUS = r"到期|已用|剩余|重置|官网|套餐|过期|流量已"
HIGH = r"高倍率|(\*|流量倍率[:：]|-[:：]| · )(([2-9][0-9]*|1[0-9]+)(\.[0-9]+)?|1\.0*[1-9][0-9]*)×?$"
MANUAL = rf"^(?!.*(?:{STATUS}))"
NORMAL = rf"^(?!.*(?:{STATUS}|{HIGH}))"
STANDARD = NORMAL + r"(?!.*(?:\*|流量倍率[:：]|-[:：]| · )0(?:\.[0-9]+)?×?$)"
SOURCE = r"(?=.*(?:\[F\]|\[T\]|\|\s*(?:高倍率\s*)?\*|流量倍率[:：]|\|\s*[0-9]+\s*$|-[A-Za-z0-9-]+-[:：][0-9]+(?:\.[0-9]+)?$))"


def rate(value):
    return NORMAL + rf".*(?:(?:\*|流量倍率[:：]|-[A-Za-z0-9-]+-[:：]){value}| · {value}×)$"


LOW = rate(r"0\.[0-9]+")
ULTRA = rate(r"0\.(?:[01][0-9]*|20*)")


# Match subscription remarks exactly, independent of subscription order.
US02 = "美国-US-2-:1"
HK00 = "🇭🇰 香港 | 00"
HK07 = "🇭🇰 香港 | 07"
US03 = "🇺🇸 美国 | 03"
US07 = "🇺🇸 美国 | 07"
NL04 = "荷兰-NL-4-:0.1"
PREFERRED = {
    "GlobalProxy": US03, "Account": US02, "AI": US02, "Google": US02, "Dev": US03,
    "Download": HK00, "Media": US03, "Telegram": HK00, "Game": US03,
    "Microsoft": HK07, "Apple": HK07, "Final": US07,
}
BUSINESS = tuple(PREFERRED)
DEFAULTS = {name: name + " 手选" for name in BUSINESS}
DEFAULTS.update({name + " 手选": node for name, node in PREFERRED.items()})
BACKUPS = {
    "GlobalProxy": "US-Fallback", "Dev": "US-Fallback", "Media": "US-Fallback",
    "Game": "US-Fallback", "Account": "US-Stable", "Google": "US-Stable",
    "Download": "HK-Fallback", "Telegram": "HK-Fallback",
}
DEFAULTS.update({
    "Final": "GlobalProxy",
    "Microsoft": "DIRECT", "Apple": "DIRECT",
    "低倍率": NL04, "高倍率": "🇭🇰 香港 | 21 | 高倍率 *3",
    "Flybit": US07, "trojanflare": US02,
})


def groups():
    rows = []

    def add(name, members, pattern="", kind="select", seconds=0, tolerance=0):
        fields = [kind, *members]
        if seconds:
            fields += ["url=https://connectivitycheck.gstatic.com/generate_204",
                       f"interval={seconds}", "timeout=5"]
        if kind == "url-test":
            fields += [f"tolerance={tolerance}", "hidden=1"]
        if kind == "select":
            if name in BUSINESS:
                fields.append("select=0")
            fields.append("policy-select-name=" + DEFAULTS[name])
        if pattern:
            fields.append("policy-regex-filter=" + pattern)
        rows.append(name + " = " + ",".join(fields))

    # Subscription binding uses the user-local remarks. Keep them distinct from group names.
    both = ["T-source", "F-source", "use=true"]
    all_nodes = MANUAL + SOURCE + ".*$"
    five = MANUAL + SOURCE + ".*(" + "|".join(REGIONS) + ").*$"
    vendors = ["Flybit", "trojanflare"]
    common = ["GlobalProxy", "Auto", "Emergency"]
    economy = ["低倍率", "低倍率自动", "超低倍率自动"]
    ai = ["美国自动", "日本自动", "新加坡自动", "AI-Fallback", "GlobalProxy"]
    ai_filter = MANUAL + SOURCE + ".*(美国|日本|新加坡).*$"
    # Shadowrocket can drop static choices when a selector also filters nodes.
    # Keep the first member and the named default in agreement on fresh imports.
    filters = {}

    def service(name, members, pattern):
        members = list(members)
        if name in BACKUPS:
            members.insert(0, BACKUPS[name])
        manual = name + " 手选"
        default = DEFAULTS[name]
        if name not in ("Account", "AI", "Google") and "低倍率" not in members:
            members.append("低倍率")
        members.append("高倍率")
        choices = [default, *[m for m in [manual, *members] if m != default]]
        add(name, choices)
        filters[name] = pattern

    service("GlobalProxy", ["美国自动", "Auto", "Emergency", *AUTO[:-1], "低倍率", *vendors], all_nodes)
    service("Account", ["美国自动", *AUTO[:-1], *common, "DIRECT"], all_nodes)
    service("AI", ai, ai_filter)
    service("Google", ["AI", *ai], ai_filter)
    service("Dev", ["美国自动", *AUTO[:-1], *common, *economy, *vendors], all_nodes)
    service("Download", ["低倍率自动", "超低倍率自动", "低倍率", "美国自动", *AUTO[:-1],
                         "Auto", "Emergency", "GlobalProxy", *vendors], all_nodes)
    service("Media", ["美国自动", *economy[:2], *AUTO[:-1], "超低倍率自动", "Google", *common, *vendors], all_nodes)
    service("Telegram", ["新加坡自动", "香港自动", "日本自动", "GlobalProxy", "Emergency"], MANUAL + SOURCE + ".*(香港|日本|新加坡).*$")
    service("Game", ["DIRECT", *AUTO, *common, "低倍率", *vendors], all_nodes)
    for name in ("Microsoft", "Apple"):
        service(name, ["DIRECT", *AUTO, *common, *vendors], five)
    service("Final", ["GlobalProxy", "DIRECT", *AUTO, "Auto", "Emergency", *vendors], all_nodes)
    for name in BUSINESS:
        add(name + " 手选", both, filters[name])

    add("低倍率", both, LOW)
    add("高倍率", both, rf"^(?!.*(?:{STATUS})).*(?:{HIGH}).*$")
    for vendor, label in zip(vendors, ("F-source", "T-source")):
        add(vendor, [label, "use=true"], MANUAL + ".*$")
    for name, members in (
        ("US-Fallback", ["US-T-Auto", "US-F-Auto"]),
        ("HK-Fallback", ["HK-F-Auto", "HK-T-Auto"]),
        ("US-Stable", ["T-US-02", "US-T-Auto", "US-F-Auto"]),
        ("AI-Fallback", ["US-Fallback", "日本自动", "新加坡自动"]),
        ("Emergency", ["HK-Fallback", "日本自动", "新加坡自动", "台湾自动", "US-Fallback"]),
    ):
        add(name, members, kind="fallback", seconds=300)
    add("Auto", both, STANDARD + ".*(" + "|".join(REGIONS) + ").*$", "url-test", 600, 30)
    for region, tolerance in zip(REGIONS, (20, 25, 25, 30, 50)):
        add(region + "自动", both, STANDARD + ".*" + region + ".*$", "url-test",
            900 if region == "美国" else 600, tolerance)
    # T's Hong Kong nodes are labelled 0.7x. Keep them as the second source.
    for code, region in (("US", "美国"), ("HK", "香港")):
        for source in ("T", "F"):
            prefix = NORMAL if (code, source) == ("HK", "T") else STANDARD
            add(f"{code}-{source}-Auto", [source + "-source", "use=true"],
                prefix + ".*" + region + ".*$", "url-test", 600, 80)
    # Match the preferred T node across raw and normalized subscription labels.
    add("T-US-02", ["T-source", "use=true"],
        STANDARD + r".*美国(?:-US-0?2-(?:流量倍率)?[:：]1(?:\.0+)?| \[T\] US-02 · 1(?:\.0+)?×)$",
        "url-test", 600, 80)
    add("低倍率自动", both, LOW, "url-test", 900, 50)
    add("超低倍率自动", both, ULTRA, "url-test", 1800, 100)
    return rows
