"""Mocked R27 runtime lifecycle checks, no GPU or real server required."""
from pathlib import Path
from unittest import TestCase, mock
from ruiki import desktop as d, preflight_r27 as p


class RuntimeCoreTests(TestCase):
    def setUp(self):
        self.model=Path("fixture.gguf")
        self.server=Path("fixture/server")
        self.receipt={"server_sha256":d.SERVER_SHA}
        self.good={"available_ram_bytes":10*d.GIB,"free_vram_bytes":5*d.GIB}
        patches={
            "verified":mock.patch("scripts.diagnose_r25.verified_install",return_value=(self.model,self.server,99,self.receipt)),
            "resources":mock.patch("scripts.install.resources",return_value=self.good),
            "ready":mock.patch("scripts.setup_windows.wait_ready"),
            "port":mock.patch.object(d,"port_available",return_value=True),
            "launch":mock.patch.object(d.subprocess,"Popen"),
        }
        for name, patcher in patches.items():
            setattr(self,name,patcher.start())
            self.addCleanup(patcher.stop)

    def test_unknown_or_low_resources_block_launch(self):
        for res in ({"available_ram_bytes":None,"free_vram_bytes":5*d.GIB},
                    {"available_ram_bytes":10*d.GIB-1,"free_vram_bytes":5*d.GIB},
                    {"available_ram_bytes":10*d.GIB,"free_vram_bytes":None},
                    {"available_ram_bytes":10*d.GIB,"free_vram_bytes":5*d.GIB-1}):
            with self.subTest(res=res):
                self.resources.return_value=res
                with self.assertRaisesRegex(ValueError,"LOW_"):
                    d.start_model(Path.cwd())
        self.launch.assert_not_called()

    def test_busy_port_blocks_launch(self):
        self.port.return_value=False
        with self.assertRaisesRegex(ValueError,"PORT_BUSY"):
            d.start_model(Path.cwd())
        self.launch.assert_not_called()

    def test_failed_health_stops_only_owned_process(self):
        self.ready.side_effect=ValueError("SERVER_NOT_READY")
        child=self.launch.return_value
        child.poll.return_value=None
        with self.assertRaisesRegex(ValueError,"SERVER_NOT_READY"):
            d.start_model(Path.cwd())
        child.terminate.assert_called_once()
        child.wait.assert_called_once_with(timeout=10)
        self.assertFalse(self.launch.call_args.kwargs["shell"])

    def test_normal_exit_and_interrupt(self):
        child=self.launch.return_value
        child.poll.side_effect=[None,0]
        child.wait.return_value=0
        self.assertEqual(d.start_model(Path.cwd()),0)
        child.terminate.assert_not_called()
        child.poll.side_effect=None
        child.poll.return_value=None
        child.wait.side_effect=[KeyboardInterrupt(),0]
        self.assertEqual(d.start_model(Path.cwd()),130)
        child.terminate.assert_called_once()

    def test_preflight_headroom_separate_from_offline_readiness(self):
        self.resources.return_value={"available_ram_bytes":None,"free_vram_bytes":5*d.GIB}
        report=p.preflight(Path("missing"),check_resources=True)
        self.assertEqual(report["checks"]["gpu_headroom"]["status"],"FAIL")
        self.assertFalse(report["checks"]["gpu_headroom"]["required"])
        self.assertEqual(report["checks"]["gpu_headroom"]["detail"]["reason"],"LOW_AVAILABLE_RAM")
        self.assertEqual(report["model_status"],"NOT_VERIFIED")
        self.assertEqual(report["acceptance"],"NOT_ASSESSED")
        self.launch.assert_not_called()
