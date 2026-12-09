import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from scripts import run_distillation_d01 as r


class ControlledProbeTests(TestCase):
    def test_destination_and_resource_gates(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            baseline=root/"baseline"
            baseline.mkdir()
            for where in (baseline,baseline/"nested",r.ROOT):
                with self.assertRaisesRegex(ValueError,"REPORT_LOCATION"):
                    r.destination(where,baseline)
            path=r.destination(root/"reports",baseline)
            path.parent.mkdir()
            path.write_text('{"unrelated":true}',encoding="utf-8")
            with self.assertRaisesRegex(ValueError,"REPORT_EXISTING"):
                r.destination(path.parent,baseline)
            path.write_text(json.dumps({"experiment":r.EXPERIMENT}),encoding="utf-8")
            self.assertEqual(r.destination(path.parent,baseline),path)
        for res in ({"available_ram_bytes":None,"free_vram_bytes":8*r.GIB},
                    {"available_ram_bytes":12*r.GIB,"free_vram_bytes":None},
                    {"available_ram_bytes":12*r.GIB,"free_vram_bytes":4*r.GIB}):
            with self.assertRaises(ValueError):
                r.require_resources(res)
        r.require_resources({"available_ram_bytes":12*r.GIB,"free_vram_bytes":6*r.GIB})
        self.assertIn("127.0.0.1",r.launch_args("m","s",99))
        with self.assertRaises(ValueError):
            r.launch_args("m","s",0)

    def test_stop_owned_timeout(self):
        process=mock.Mock()
        process.poll.return_value=None
        process.wait.side_effect=[subprocess.TimeoutExpired("fixture",10),0]
        r.stop_owned(process)
        process.terminate.assert_called_once()
        process.kill.assert_called_once()

    def test_busy_port_never_launches_and_reports(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            baseline=root/"baseline"
            baseline.mkdir()
            model=baseline/"model"
            server=baseline/"server"
            receipt={"server_sha256":r.SERVER_SHA,"runtime_tag":"fixture"}
            with mock.patch.object(r,"fingerprint",return_value="fixture"),mock.patch.object(r,"source_identity",return_value={}),mock.patch.object(r,"verified_install",return_value=(model,server,99,receipt)),mock.patch.object(r,"resources",return_value={"available_ram_bytes":12*r.GIB,"free_vram_bytes":6*r.GIB}),mock.patch.object(r,"port_free",return_value=False),mock.patch.object(r,"hash_file",side_effect=[r.MODEL_HASH,r.SERVER_SHA]),mock.patch.object(r.subprocess,"Popen") as launch:
                result=r.run(baseline,root/"reports",1)
                launch.assert_not_called()
            self.assertEqual(result["error_code"],"PORT_BUSY")
            self.assertEqual(result["status"],"ERROR")
            self.assertEqual(result["cleanup"],"NOT_STARTED")
            self.assertEqual(json.loads((root/"reports"/r.REPORT_NAME).read_text()),result)

    def test_failed_health_stops_owned_process(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp)
            baseline=root/"baseline"
            baseline.mkdir()
            model=baseline/"model"
            server=baseline/"server"
            receipt={"server_sha256":r.SERVER_SHA,"runtime_tag":"fixture"}
            with mock.patch.object(r,"fingerprint",return_value="fixture"),mock.patch.object(r,"source_identity",return_value={}),mock.patch.object(r,"verified_install",return_value=(model,server,99,receipt)),mock.patch.object(r,"resources",return_value={"available_ram_bytes":12*r.GIB,"free_vram_bytes":6*r.GIB}),mock.patch.object(r,"port_free",return_value=True),mock.patch.object(r,"hash_file",side_effect=[r.MODEL_HASH,r.SERVER_SHA]),mock.patch.object(r.subprocess,"Popen") as launch,mock.patch.object(r,"StartupLog") as log,mock.patch.object(r,"wait_ready",side_effect=ValueError("SERVER_NOT_READY")),mock.patch.object(r,"evaluate") as evaluate:
                launch.return_value.poll.return_value=None
                log.return_value.result=None
                log.return_value.evidence=[]
                result=r.run(baseline,root/"reports",1)
                launch.return_value.terminate.assert_called_once()
                launch.return_value.stdout.close.assert_called_once()
                evaluate.assert_not_called()
            self.assertEqual(result["error_code"],"SERVER_NOT_READY")
            self.assertEqual(result["cleanup"],"OWNED_PROCESS_STOPPED")
            self.assertEqual(result["status"],"ERROR")
