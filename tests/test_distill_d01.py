from unittest import TestCase
from ruiki import distill_d01 as d


class DistillD01Tests(TestCase):
    def setUp(self):
        self.row = d.fixture(1,"PASS",240,"synthetic diagnostic "*50)
        self.scope = "synthetic-lab"
        self.preview = d.project(self.row,scope=self.scope)

    def test_fixture_oracle_and_recovery(self):
        report = d.experiment()
        self.assertEqual(report["status"],"PASS")
        self.assertEqual([c["projected"] for c in report["cases"]],[True,True,True,False])
        self.assertLess(report["delivered_bytes"],report["raw_bytes"])
        self.assertEqual(d.recover(self.row,self.preview,scope=self.scope,approved=True),
                         d.validate(self.row))
        self.assertEqual(report["promotion"],"NOT_AUTHORIZED")

    def test_reject_stale_tampered_and_unauthorized(self):
        for changes in ({"revision":2},{"value":241},{"guard":"different"},
                        {"diagnostic_detail":"other "*100}):
            with self.subTest(changes=list(changes)),self.assertRaisesRegex(ValueError,"D01_STALE"):
                d.recover(dict(self.row,**changes),self.preview,scope=self.scope,approved=True)
        with self.assertRaisesRegex(ValueError,"D01_STALE"):
            d.recover(self.row,self.preview+b" ",scope=self.scope,approved=True)
        with self.assertRaisesRegex(ValueError,"D01_APPROVAL"):
            d.recover(self.row,self.preview,scope=self.scope)
        with self.assertRaisesRegex(ValueError,"D01_SCOPE"):
            d.recover(self.row,self.preview,scope="different",approved=True)

    def test_invalid_behavior_not_only_assertions(self):
        for key in ("guard","unit","status","revision"):
            missing = dict(self.row)
            del missing[key]
            with self.subTest(key=key),self.assertRaisesRegex(ValueError,"D01_SCHEMA"):
                d.project(missing,scope=self.scope)
        for changes in ({"extra":"unclassified"},{"guard":""},{"value":True},
                        {"status":"UNKNOWN"},{"revision":0},{"diagnostic_detail":"x"*9000}):
            with self.subTest(changes=list(changes)),self.assertRaises(ValueError):
                d.project(dict(self.row,**changes),scope=self.scope)

    def test_no_projection_when_overhead_exceeds_gain(self):
        short = d.fixture(4,"PASS",12,"")
        self.assertIsNone(d.project(short,scope=self.scope))
