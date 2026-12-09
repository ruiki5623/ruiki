from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from ruiki import distill_d02 as d, feedback_d06 as f
from ruiki.skills_r27 import SkillBook


class DistillationTests(TestCase):
    def test_d02_oracle(self):
        r=d.experiment()
        self.assertEqual(r["status"],"PASS")
        self.assertEqual((r["active"],r["distinct_shapes"]),(6,5))
        self.assertEqual(r["promotion"],"NOT_AUTHORIZED")

    def test_d02_corrupt_registry_denied(self):
        with TemporaryDirectory() as tmp, SkillBook(Path(tmp)/"s.db") as b:
            b.save("a",d.completed("tìm file ESP32"),sample="ESP32",observed=True)
            with b.db:
                b.db.execute("UPDATE skills SET digest='bad' WHERE name='a'")
            with self.assertRaisesRegex(ValueError,"SKILL_INTEGRITY"):
                d.inspect(b)
            self.assertFalse(b.db.in_transaction)
            self.assertEqual(b.list()[0]["digest"],"bad")

    def test_d06_oracles(self):
        r=f.experiment()
        self.assertEqual(r["status"],"PASS")
        self.assertEqual(len(r["cases"]),7)
        self.assertEqual(r["promotion"],"NOT_AUTHORIZED")

    def test_d06_invalid_contracts(self):
        target=f.Target("rpm",230,250,2)
        for obs in ([f.Observation(1,"ms",240,True)],
                    [f.Observation(2,"rpm",240,True)],
                    [f.Observation(1,"rpm",True,True)],
                    [f.Observation(1,"rpm",float("nan"),True)],
                    [f.Observation(1,"rpm",240,1)],
                    [f.Observation(i,"rpm",240,True) for i in (1,2,3)]):
            with self.subTest(obs=obs),self.assertRaises(ValueError):
                f.assess(target,obs)
        with self.assertRaises(ValueError):
            f.assess(f.Target("rpm",250,230,2),[])
        self.assertEqual(f.assess(target,[f.Observation(1,"rpm",240,False)])["status"],"UNKNOWN")
