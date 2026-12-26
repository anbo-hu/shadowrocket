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
DEFAULTS = {
    "GlobalProxy": "美国自动", "Account": "Account 手选", "AI": "AI 手选", "Google": "AI", "Dev": "Dev 手选",
    "Download": "低倍率自动",
    "Media": "美国自动", "Telegram": "Telegram 手选", "Game": "Game 手选",
    "Microsoft": "DIRECT", "Apple": "DIRECT", "低倍率": "日本-OS-2-:0.6",
    "高倍率": "🇭🇰 香港 | 21 | 高倍率 *3", "Flybit": "🇺🇸 美国 | 03",
    "trojanflare": US02, "Final": "GlobalProxy",
}


BUSINESS = ("GlobalProxy", "Account", "AI", "Google", "Dev", "Download", "Media", "Telegram",
            "Game", "Microsoft", "Apple", "Final")
DEFAULTS.update({name + " 手选": US02 for name in BUSINESS})
DEFAULTS["Telegram 手选"] = "🇸🇬 新加坡 | 01"
DEFAULTS["Game 手选"] = "🇭🇰 香港 | 01"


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
    common = ["GlobalProxy", "Auto", "Fallback"]
    economy = ["低倍率", "低倍率自动", "超低倍率自动"]
    ai = ["美国自动", "日本自动", "新加坡自动", "AI-Fallback", "GlobalProxy"]
    ai_filter = MANUAL + SOURCE + ".*(美国|日本|新加坡).*$"
    # Shadowrocket can drop static choices when a selector also filters nodes.
    # Keep the first member and the named default in agreement on fresh imports.
    filters = {}

    def service(name, members, pattern):
        members = list(members)
        manual = name + " 手选"
        default = DEFAULTS[name]
        if name not in ("Account", "AI", "Google") and "低倍率" not in members:
            members.append("低倍率")
        members.append("高倍率")
        choices = [default, *[m for m in [manual, *members] if m != default]]
        add(name, choices)
        filters[name] = pattern

    service("GlobalProxy", ["美国自动", "Auto", "Fallback", *AUTO[:-1], "低倍率", *vendors], all_nodes)
    service("Account", ["美国自动", *AUTO[:-1], *common, "DIRECT"], all_nodes)
    service("AI", ai, ai_filter)
    service("Google", ["AI", *ai], ai_filter)
    service("Dev", ["美国自动", *AUTO[:-1], *common, *economy, *vendors], all_nodes)
    service("Download", ["低倍率自动", "超低倍率自动", "低倍率", "美国自动", *AUTO[:-1],
                         "Auto", "Fallback", "GlobalProxy", *vendors], all_nodes)
    service("Media", ["美国自动", *economy[:2], *AUTO[:-1], "超低倍率自动", "Google", *common, *vendors], all_nodes)
    service("Telegram", ["新加坡自动", "香港自动", "日本自动", "GlobalProxy"], MANUAL + SOURCE + ".*(香港|日本|新加坡).*$")
    service("Game", ["DIRECT", *AUTO, *common, "低倍率", *vendors], all_nodes)
    for name in ("Microsoft", "Apple"):
        service(name, ["DIRECT", *AUTO, *common, *vendors], five)
    service("Final", ["GlobalProxy", "DIRECT", *AUTO, "Auto", "Fallback", *vendors], all_nodes)
    for name in BUSINESS:
        add(name + " 手选", both, filters[name])

    add("低倍率", both, LOW)
    add("高倍率", both, rf"^(?!.*(?:{STATUS})).*(?:{HIGH}).*$")
    for vendor, label in zip(vendors, ("F-source", "T-source")):
        add(vendor, [label, "use=true"], MANUAL + ".*$")
    add("Fallback", ["香港自动", "日本自动", "新加坡自动", "台湾自动", "美国自动"],
        kind="fallback", seconds=600)
    add("AI-Fallback", ["美国自动", "日本自动", "新加坡自动"], kind="fallback", seconds=600)
    add("Auto", both, STANDARD + ".*(" + "|".join(REGIONS) + ").*$", "url-test", 600, 30)
    for region, tolerance in zip(REGIONS, (20, 25, 25, 30, 50)):
        add(region + "自动", both, STANDARD + ".*" + region + ".*$", "url-test",
            900 if region == "美国" else 600, tolerance)
    add("低倍率自动", both, LOW, "url-test", 900, 50)
    add("超低倍率自动", both, ULTRA, "url-test", 1800, 100)
    return rows
