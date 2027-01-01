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


US = "⭐ Default · US"
HK = "⭐ Default · HK"
ACCOUNT = "⭐ Default · Account"
FAST = "⚡ Default · Fast"
ECONOMY = "💰 Default · Economy"
DEFAULTS = {
    "GlobalProxy": US, "Account": ACCOUNT, "AI": ACCOUNT, "Google": ACCOUNT,
    "Dev": US, "Download": HK, "Media": US, "Telegram": HK, "Game": US,
    "Microsoft": HK, "Apple": HK, "低倍率": ECONOMY, "高倍率": FAST,
    "Flybit": "US-F-Auto", "trojanflare": "US-T-Auto", "Final": "GlobalProxy",
}
CHAINS = {
    US: ["F-美国-03", "F-美国-05", "US-Fallback"],
    HK: ["F-香港-04", "F-香港-07", "HK-Fallback"],
    ACCOUNT: ["T-US-02", "T-US-03", "US-Fallback"],
    FAST: ["F-香港-21", "HK-Fallback"],
    ECONOMY: ["T-NL-04", "超低倍率自动", "低倍率自动"],
}
# Raw subscription, abbreviated mobile labels and normalized desktop labels.
PINS = {}
for region, number in (("香港", "04"), ("香港", "07"), ("美国", "03"), ("美国", "05")):
    PINS[f"F-{region}-{number}"] = STANDARD + rf".*{region}\s*(?:\||\[F\])\s*{number}$"
PINS["F-香港-21"] = MANUAL + r".*香港\s*(?:\|\s*21\s*\|\s*(?:高倍率\s*)?\*3(?:\.0+)?|\[F\]\s*21 · 3(?:\.0+)?×)$"
for region, code, number, value in (("美国", "US", 2, r"1(?:\.0+)?"),
                                    ("美国", "US", 3, r"1(?:\.0+)?"),
                                    ("荷兰", "NL", 4, r"0\.10*")):
    PINS[f"T-{code}-0{number}"] = (
        MANUAL + rf".*{region}(?:-{code}-0?{number}-(?:流量倍率)?[:：]{value}"
        rf"| \[T\] {code}-0{number} · {value}×)$"
    )


def groups():
    rows = []

    def add(name, members, pattern="", kind="select", seconds=0, tolerance=0):
        fields = [kind, *members]
        if seconds:
            fields += ["url=https://connectivitycheck.gstatic.com/generate_204",
                       f"interval={seconds}", "timeout=5"]
        if kind == "url-test":
            fields.append(f"tolerance={tolerance}")
        if kind != "select" or name in ("Final", "Final 手选"):
            fields.append("hidden=1")
        if name in DEFAULTS:
            fields += ["select=0", "policy-select-name=" + DEFAULTS[name]]
        if pattern:
            fields.append("policy-regex-filter=" + pattern)
        rows.append(name + " = " + ",".join(fields))

    # Keep dynamic node filters separate from static choices on iOS.
    both = ["T-source", "F-source", "use=true"]
    all_nodes = MANUAL + SOURCE + ".*$"
    five = MANUAL + SOURCE + ".*(" + "|".join(REGIONS) + ").*$"
    ai_filter = MANUAL + SOURCE + ".*(美国|日本|新加坡).*$"
    filters = {
        "AI": ai_filter, "Google": ai_filter, "Microsoft": five, "Apple": five,
        "Telegram": MANUAL + SOURCE + ".*(香港|日本|新加坡).*$",
        "低倍率": LOW, "高倍率": MANUAL + rf".*(?:{HIGH}).*$",
        "Flybit": MANUAL + ".*$", "trojanflare": MANUAL + ".*$",
    }
    vendors = {"Flybit": "F", "trojanflare": "T"}
    regions = ["香港自动", "美国自动", "日本自动", "新加坡自动", "台湾自动"]
    common = [*regions, "Auto", "Emergency", "GlobalProxy"]
    economy = ["低倍率", "超低倍率自动", "低倍率自动"]
    ai = ["美国自动", "日本自动", "新加坡自动", "AI-Fallback", "GlobalProxy"]
    choices = {
        "GlobalProxy": ["HK-Fallback", *regions, "Auto", "Emergency", "低倍率", "高倍率", *vendors],
        "Account": ["DIRECT", *common, "高倍率"],
        "AI": [*ai, "高倍率"], "Google": [*ai, "AI", "高倍率"],
        "Dev": [*common, *economy, "高倍率", *vendors],
        "Download": [*common, *economy, "高倍率", *vendors],
        "Media": [*common, "Google", *economy, "高倍率", *vendors],
        "Telegram": ["香港自动", "日本自动", "新加坡自动", "Emergency", "GlobalProxy", "低倍率", "高倍率"],
        "Final": ["DIRECT", *regions, "Auto", "Emergency", "低倍率", "高倍率", *vendors],
        "低倍率": [], "高倍率": [],
    }
    for name in ("Game", "Microsoft", "Apple"):
        choices[name] = ["DIRECT", *common, "低倍率", "高倍率", *vendors]
    for name, source in vendors.items():
        choices[name] = [f"HK-{source}-Auto"]
    for name, default in DEFAULTS.items():
        backup = [CHAINS[default][-1]] if default in (US, HK, ACCOUNT) else []
        add(name, [default, *backup, *choices[name], name + " 手选"])
    for name in DEFAULTS:
        sources = [vendors[name] + "-source", "use=true"] if name in vendors else both
        add(name + " 手选", sources, filters.get(name, all_nodes))

    for name, members in CHAINS.items():
        add(name, members, kind="fallback", seconds=120)
    for name, members in (
        ("US-Fallback", ["US-T-Auto", "US-F-Auto"]),
        ("HK-Fallback", ["HK-F-Auto", "HK-T-Auto"]),
        ("AI-Fallback", ["US-Fallback", "日本自动", "新加坡自动"]),
        ("Emergency", ["HK-Fallback", "日本自动", "新加坡自动", "台湾自动", "US-Fallback"]),
    ):
        add(name, members, kind="fallback", seconds=300 if name in ("AI-Fallback", "Emergency") else 120)
    add("Auto", both, STANDARD + ".*(" + "|".join(REGIONS) + ").*$", "url-test", 300, 30)
    for region, tolerance in zip(REGIONS, (20, 25, 25, 30, 50)):
        add(region + "自动", both, STANDARD + ".*" + region + ".*$", "url-test",
            600 if region == "美国" else 300, tolerance)
    # T's Hong Kong nodes are labelled 0.7x. Keep them as the second source.
    for code, region in (("US", "美国"), ("HK", "香港")):
        for source in ("T", "F"):
            prefix = NORMAL if (code, source) == ("HK", "T") else STANDARD
            add(f"{code}-{source}-Auto", [source + "-source", "use=true"],
                prefix + ".*" + region + ".*$", "url-test", 120, 80)
    for name, pattern in PINS.items():
        add(name, [name[0] + "-source", "use=true"], pattern, "url-test", 120, 0)
    add("低倍率自动", both, LOW, "url-test", 600, 50)
    add("超低倍率自动", both, ULTRA, "url-test", 900, 100)
    return rows
