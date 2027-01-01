import json
import re
import unittest

from audit import check_groups, validate
from build import extract, read, render
from groups import groups


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ad = read("generated/Advertising.list").splitlines()
        cls.direct = read("generated/Top500Direct.list").splitlines()
        cls.lock = json.loads(read("generated/sources.json"))
        cls.profile = read("Heaven.conf")

    def reject(self, before, after, message):
        self.assertTrue(before in self.profile, f"missing test target {before!r}")
        with self.assertRaisesRegex(ValueError, message):
            validate(self.profile.replace(before, after, 1), self.ad, self.direct, self.lock)

    def test_reproduce(self):
        self.assertEqual(render(self.ad, self.direct, self.lock), self.profile)

    def test_windows_selections(self):
        self.reject("policy-select-name=⭐ Default · Account", "policy-select-name=新加坡自动", "selection drift")
        self.reject(",Microsoft 手选,select=0", ",select=0", "manual link")
        self.reject(",policy-select-name=⭐ Default · US", "", "static selector options")
        self.reject("AI = select,⭐ Default · Account", "AI = select,⭐ Default · Account,policy-select-name=AI", "duplicate option")

    def test_static_and_manual_separation(self):
        self.reject("Dev = select,", "Dev = select,policy-regex-filter=.*,", "static selector")
        self.reject(",Dev 手选,select=0", ",Media 手选,select=0", "manual link")
        self.reject("Dev 手选 = select,", "Dev 手选 = select,hidden=1,", "automatic visibility")
        self.reject("AI 手选 = select,T-source,F-source", "AI 手选 = select,F-source",
                    "subscription scope")
        self.reject("Apple = select,⭐ Default · HK,HK-Fallback,DIRECT", "Apple = select,DIRECT,HK-Fallback,⭐ Default · HK",
                    "default order")
        self.reject("select=0", "select=1", "static selector")
        rows = groups()
        rows[10], rows[11] = rows[11], rows[10]
        with self.assertRaisesRegex(ValueError, "group inventory or order"):
            check_groups("\n".join(rows))

    def test_manual_scope(self):
        self.reject("DOMAIN,accounts.google.com,Google", "DOMAIN,accounts.google.com,Google 手选",
                    "invalid rule target")
        self.reject(".*(美国|日本|新加坡).*$", ".*(美国|新加坡).*$", "manual region")

    def test_resolved_windows_defaults(self):
        selected = dict(re.findall(r"^(.+?) = select,.*?policy-select-name=([^,\n]+)",
                                   self.profile, re.M))
        expected = {
            **dict.fromkeys(("GlobalProxy", "Dev", "Game", "Media"), "⭐ Default · US"),
            **dict.fromkeys(("Account", "AI", "Google"), "⭐ Default · Account"),
            **dict.fromkeys(("Microsoft", "Apple", "Telegram", "Download"), "⭐ Default · HK"),
            "低倍率": "💰 Default · Economy", "高倍率": "⚡ Default · Fast",
            "Flybit": "US-F-Auto", "trojanflare": "US-T-Auto", "Final": "GlobalProxy",
        }
        self.assertEqual(selected, expected)
        for key in ("Microsoft", "Apple"):
            self.assertIn(key + " = select,⭐ Default · HK,HK-Fallback,DIRECT,", self.profile)

    def test_manual_node_and_backup(self):
        self.reject("Dev 手选 = select,", "Dev 手选 = select,policy-select-name=🇺🇸 美国 | 03,",
                    "selection pinned")
        self.reject("Game = select,⭐ Default · US,US-Fallback,", "Game = select,⭐ Default · US,",
                    "regional backup: Game")
        self.reject("US-Fallback,HK-Fallback,香港自动", "US-Fallback,HK-Fallback,F-美国-03,香港自动",
                    "standalone pin")
        self.reject("香港自动,美国自动,日本自动", "美国自动,香港自动,日本自动", "candidate order")
        self.reject("Flybit 手选 = select,F-source", "Flybit 手选 = select,T-source", "scope")

    def test_default_chains(self):
        for chain in ("F-美国-03,F-美国-05,US-Fallback", "F-香港-04,F-香港-07,HK-Fallback",
                      "T-US-02,T-US-03,US-Fallback", "F-香港-21,HK-Fallback",
                      "T-NL-04,超低倍率自动,低倍率自动"):
            self.reject(chain, ",".join(reversed(chain.split(","))), "fallback order")
        self.reject("interval=120,timeout=5", "interval=120,timeout=50", "health check")
        self.reject("T-US-03 = url-test,T-source", "T-US-03 = url-test,F-source", "scope")
        self.assertNotIn("US-Stable", self.profile)
        self.assertNotIn("F-美国-07", self.profile)

    def test_download_and_high_rate(self):
        self.reject("Download = select,⭐ Default · HK,HK-Fallback",
                    "Download = select,HK-Fallback,⭐ Default · HK", "default order")
        self.reject("DOMAIN,release-assets.githubusercontent.com,Download",
                    "DOMAIN,release-assets.githubusercontent.com,Dev", "route regression")
        self.reject("AI-Fallback = fallback,US-Fallback", "AI-Fallback = fallback,高倍率", "fallback order: AI-Fallback")
        patterns = {s.split(" = ")[0]: re.compile(s.split("policy-regex-filter=")[1])
                    for s in groups() if "policy-regex-filter=" in s}
        for rate in ("0.2", "1", "1.00", "1.01", "1.5", "2", "3.0", "10"):
            for label in (f"日本 | 21 | *{rate}", f"日本-OS-2-:{rate}",
                          f"日本-OS-2-流量倍率：{rate}", f"日本 [T] OS-02 · {rate}×"):
                self.assertRegex(label, patterns["Download 手选"])
                self.assertEqual(bool(patterns["高倍率 手选"].search(label)), float(rate) > 1)
                self.assertEqual(bool(patterns["日本自动"].search(label)), float(rate) == 1)

    def test_failover(self):
        self.reject("Emergency = fallback,HK-Fallback", "Emergency = fallback,Game", "cycle")
        self.reject("US-Fallback = fallback,US-T-Auto,US-F-Auto",
                    "US-Fallback = fallback,US-F-Auto,US-T-Auto", "fallback order")
        self.reject("US-T-Auto = url-test,T-source", "US-T-Auto = url-test,F-source",
                    "subscription scope")
        self.reject("interval=300,timeout=5", "interval=300,timeout=50", "health check")
        filters = {s.split(" = ")[0]: re.compile(s.split("policy-regex-filter=")[1])
                   for s in groups() if "policy-regex-filter=" in s}
        for label in ("美国-US-2-:1", "美国-US-02-流量倍率：1.0", "🇺🇸 美国 [T] US-02 · 1×"):
            self.assertRegex(label, filters["T-US-02"])
        for label in ("美国-US-12-:1", "美国-US-2-:1.2", "美国-US-2-:0.7"):
            self.assertNotRegex(label, filters["T-US-02"])
        for pool, good, bad in (("F-香港-04", "🇭🇰 香港 [F] 04", "香港 | 04 | *3"),
                                ("F-香港-07", "🇭🇰 香港 | 07", "香港 | 070"),
                                ("F-美国-03", "🇺🇸 美国 [F] 03", "美国 | 03 | *0.2"),
                                ("F-美国-05", "🇺🇸 美国 | 05", "美国 | 15"),
                                ("F-香港-21", "🇭🇰 香港 [F] 21 · 3.0×", "香港 | 21 | 高倍率 *30"),
                                ("T-US-03", "美国-US-3-流量倍率:1", "美国-V6-US3-:1"),
                                ("T-NL-04", "🇳🇱 荷兰 [T] NL-04 · 0.10×", "荷兰-NL-4-:1"),
                                ("HK-T-Auto", "中国香港-HK-1-:0.7", "美国-US-2-:1"),
                                ("HK-F-Auto", "香港 | 00", "香港 | 21 | 高倍率 *3"),
                                ("US-T-Auto", "美国-US-2-:1", "美国-US-2-:1.1"),
                                ("US-F-Auto", "美国 | 01", "美国 | 11 | *0.2")):
            self.assertRegex(good, filters[pool])
            self.assertNotRegex(bad, filters[pool])

    def test_steam_cloud(self):
        self.reject("steamcloud*.storage.googleapis.com,Game",
                    "steamcloud*.storage.googleapis.com,Google", "Steam Cloud priority")
        self.reject("steamcloud*.s3.*.amazonaws.com", "steamcloud*.s3.eu.amazonaws.com",
                    "route regression")
        self.assertLess(self.profile.index("# SteamCloud"),
                        self.profile.index("DOMAIN-SUFFIX,googleapis.com,Google"))

    def test_mobile_labels(self):
        filters = {s.split(" = ")[0]: re.compile(s.split("policy-regex-filter=")[1])
                   for s in groups() if "policy-regex-filter=" in s}
        for label in ("美国-US-2-:1", "日本-TY-5-HY2-:1", "日本-FW-JP3-:0.6", "新加坡-SG-1-:1"):
            for name in ("AI", "Google", "Dev", "Media", "Game", "GlobalProxy", "Final"):
                self.assertRegex(label, filters[name + " 手选"])
        for label in ("中国香港-HK-1-:0.7", "荷兰-NL-4-:0.1", "英国-UK-1-:0.9"):
            self.assertRegex(label, filters["低倍率 手选"])
            self.assertNotRegex(label, filters["AI 手选"])
        self.assertRegex("荷兰-NL-4-:0.1", filters["超低倍率自动"])
        self.assertNotRegex("美国-US-2-:1", filters["Telegram 手选"])
        self.assertNotRegex("剩余流量-US-2-:0.1", filters["低倍率 手选"])

    def test_cycle(self):
        self.reject("AI = select,⭐ Default · Account,US-Fallback", "AI = select,⭐ Default · Account,Google", "cycle")

    def test_bad_economy(self):
        rows = groups()
        rows[-1] = rows[-1].split("policy-regex-filter=")[0] + "policy-regex-filter=.*"
        with self.assertRaisesRegex(ValueError, "rate boundary"):
            check_groups("\n".join(rows))

    def test_local_and_nat64(self):
        self.reject("224.0.0.0/4, 255", "255", "missing bypass")
        self.reject("ff02::/16\n", "ff02::/16, 64:ff9b::/96\n", "exclusion conflict")
        self.reject("100.64.0.0/10, 127", "127", "missing bypass")

    def test_injection(self):
        self.reject("[Host]", "[MITM]\n[Host]", "unexpected section")
        self.reject("RULE-SET,https://", "RULE-SET,https://example.invalid/", "unknown remote")
        with self.assertRaisesRegex(ValueError, "ad injection"):
            validate(self.profile, self.ad + ["FINAL,DIRECT"], self.direct, self.lock)

    def test_auth_and_cdn(self):
        self.reject("DOMAIN,login.live.com,Microsoft", "DOMAIN,login.live.com,Media", "media login")
        self.reject("DOMAIN-SUFFIX,ytimg.com,Media", "DOMAIN-SUFFIX,ytimg.com,Google", "route regression")

    def test_game_download_priority(self):
        self.reject("/GameDownload.list,Download", "/GameDownload.list,Game", "game download target")
        self.reject("/GameDownloadCN.list,DIRECT", "/GameDownloadCN.list,Download", "game download target")
        self.reject("DOMAIN,steam.apac.qtlglb.com,Download",
                    "DOMAIN,steam.apac.qtlglb.com,Game", "route regression")
        rows = self.profile.splitlines()
        entry = next(s for s in rows if "/Game/GameDownload/GameDownload.list," in s)
        rows.remove(entry)
        rows.insert(rows.index("DOMAIN-SUFFIX,xboxlive.com,Game") + 1, entry)
        with self.assertRaisesRegex(ValueError, "game download priority"):
            validate("\n".join(rows), self.ad, self.direct, self.lock)

    def test_game_and_voice(self):
        from build import game_rules, voice_rules
        self.assertNotIn("35.192.0.0/12", self.profile)
        game = game_rules(self.lock)
        self.assertIn("DOMAIN-SUFFIX,ea.com,Game", game)
        self.assertNotIn("DOMAIN,login.live.com,Game", game)
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            game_rules(dict(self.lock, game_source=["DOMAIN,example.invalid"]))
        voice = voice_rules(self.lock["voice"])
        self.assertEqual(len(voice), 2 * len(self.lock["voice"]))
        self.reject(voice[1], voice[1].replace("443", "80", 1), "Voice policy")
        for bad in ("35.192.0.0/12", "127.0.0.1/32", "224.0.0.1/32"):
            with self.assertRaises(ValueError):
                voice_rules([bad] + self.lock["voice"][1:])

    def test_scope(self):
        self.assertNotIn("[Proxy]", self.profile)
        self.assertEqual(self.profile.count("\nDownload = select,⭐ Default · HK,HK-Fallback,香港自动,"), 1)
        self.assertNotRegex(self.profile, r"(?im)^DOMAIN-SUFFIX,(stripe\.com|auth0\.com),AI")

    def test_comics(self):
        rows = self.profile.splitlines()
        comics = (
            "18comic.org jmdanjonproxy.vip jmapiproxy2.cc jmcomic.me e-hentai.org exhentai.org ehgt.org hath.network "
            "nhentai.net mangadex.org mangadex.network webtoons.com comic.naver.com webtoon-phinf.pstatic.net "
            "picacomic.com diwodiwo.xyz pixiv.net pximg.net copymanga.tv mangacopy.com mangafuna.xyz "
            "manhuagui.com baozimh.com baozicdn.com komiic.com colamanga.com mangabz.com"
        )
        start = rows.index(self.ad[-1])
        end = next(i for i, row in enumerate(rows) if row.startswith("RULE-SET,"))
        for domain in comics.split():
            rule = f"DOMAIN-SUFFIX,{domain},Media"
            self.assertEqual(rows.count(rule), 1, domain)
            self.assertIn(rule, rows[start:end])
        unrelated = (
            "qq.com ac.qq.com bilibili.com manga.bilibili.com hdslb.com qpic.cn pstatic.net naver.com "
            "kuaikanmanhua.com kkmh.com dmzj.com zaimanhua.com dm5.com manhuaren.com manhuatai.com kanman.com"
        )
        for domain in unrelated.split():
            self.assertNotIn(f"DOMAIN-SUFFIX,{domain},Media", rows)
        self.reject("DOMAIN-SUFFIX,nhentai.net,Media", "DOMAIN,i2.nhentai.net,Media", "route regression")

    def test_extraction(self):
        text = ("[Rule]\nIP-CIDR,192.0.2.1/32,Reject\n# top500 direct list update time: example\n"
                "DOMAIN-SUFFIX,live.com,Direct\nDOMAIN-SUFFIX,example.org,Direct\n"
                "DOMAIN-SUFFIX,cn,DIRECT\nFINAL,PROXY\n")
        self.assertEqual(extract(text), (["IP-CIDR,192.0.2.1/32,REJECT,no-resolve"],
                                         ["DOMAIN-SUFFIX,example.org,DIRECT"]))
        with self.assertRaises(ValueError):
            extract(text.replace("example.org,Direct", "example.org,Proxy"))


if __name__ == "__main__":
    unittest.main()
