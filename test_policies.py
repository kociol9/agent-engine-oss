import unittest
from failure_policy import classify, route, legacy_context_failure
from review_protocol import review, next_role
from provider_router import select


class FailureTests(unittest.TestCase):
    def signal(self, code="CODE_DEFECT", known=True):
        return {"code": code, "detail": "failure", "known": known}

    def test_budget(self):
        r = route(self.signal(), {"code": 1}, {"code": 1})
        self.assertEqual(r["action"], "BLOCKED_BUDGET")
        self.assertEqual(r["counters"], {"code": 1})

    def test_repeated_defect(self):
        r = route(self.signal(), {"code": 0}, {"code": 2},
                  previous=classify(self.signal())["fingerprint"])
        self.assertEqual(r["action"], "NEEDS_HUMAN")

    def test_separate_test_budget(self):
        r = route(self.signal("TEST_DEFECT"), {"code": 1, "test": 0},
                  {"code": 2, "test": 2})
        self.assertEqual(r["counters"], {"code": 1, "test": 1})

    def test_unknown(self):
        self.assertEqual(route(self.signal(known=False), {}, {})["action"],
                         "RECONCILE")

    def test_untrusted_review_text(self):
        self.assertIsNone(legacy_context_failure("Reviewer: context exceeds limit"))

    def test_invalid_signal(self):
        with self.assertRaises(ValueError):
            classify({})


class ReviewTests(unittest.TestCase):
    approve = '{"decision":"approve","reason":"OK"}'
    reject = '{"decision":"reject","reason":"Fix defect"}'

    def test_valid(self):
        self.assertEqual(review(self.approve)["decision"], "approve")

    def test_duplicate_keys(self):
        self.assertIsNone(review('{"decision":"approve","decision":"reject","reason":"OK"}'))

    def test_extra_keys(self):
        self.assertIsNone(review('{"decision":"approve","reason":"OK","extra":1}'))

    def test_flow(self):
        prior = []
        for role, message in [("planner", ""), ("developer", ""),
                              ("reviewer", self.approve), ("tester", "")]:
            self.assertEqual(next_role(prior), role)
            prior.append({"role": role, "text": message})
        self.assertIsNone(next_role(prior))

    def test_rejections_stop(self):
        prior = [{"role": "planner", "text": ""}]
        for _ in range(3):
            prior.extend([{"role": "developer", "text": ""},
                          {"role": "reviewer", "text": self.reject}])
        self.assertIsNone(next_role(prior))

    def test_invalid_role(self):
        self.assertIsNone(next_role([{"role": "tester", "text": ""}]))


class ProviderTests(unittest.TestCase):
    def test_ready(self):
        self.assertEqual(select([("a", "enabled")],
                                {"a": lambda: {"state": "ready"}})["provider"], "a")

    def test_limit(self):
        self.assertEqual(select([("a", "enabled")],
                                {"a": lambda: {"state": "limit"}})["state"],
                         "waiting_for_limit")

    def test_disabled_never_probed(self):
        self.assertEqual(select([("a", "disabled")],
                                {"a": lambda: self.fail("unexpected probe")})["state"],
                         "blocked")

    def test_unknown_stops(self):
        self.assertEqual(select([("a", "enabled"), ("b", "enabled")],
                                {"a": lambda: {"state": "unknown"},
                                 "b": lambda: self.fail("unexpected fallback")})["state"],
                         "blocked")

    def test_duplicate_policy(self):
        with self.assertRaises(ValueError):
            select([("a", "enabled"), ("a", "disabled")], {})

    def test_missing_adapter(self):
        self.assertEqual(select([("a", "enabled")], {})["reason"], "ADAPTER_UNAVAILABLE")


if __name__ == "__main__":
    unittest.main()
