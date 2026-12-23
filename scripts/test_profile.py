import json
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
        self.assertIn(before, self.profile)
        with self.assertRaisesRegex(ValueError, message):
            validate(self.profile.replace(before, after, 1), self.ad, self.direct, self.lock)

    def test_reproduce(self):
        self.assertEqual(render(self.ad, self.direct, self.lock), self.profile)

    def test_cycle(self):
        self.reject("AI = select,美国自动", "AI = select,Google", "cycle")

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

    def test_scope(self):
        self.assertNotIn("[Proxy]", self.profile)
        self.assertNotIn("Download =", self.profile)
        self.assertNotIn("DOMAIN-SUFFIX,18comic.org,Media", self.profile)
        self.assertNotIn("DOMAIN-SUFFIX,nhentai.net,Media", self.profile)
        self.assertNotRegex(self.profile, r"(?im)^DOMAIN-SUFFIX,(stripe\.com|auth0\.com),AI")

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
