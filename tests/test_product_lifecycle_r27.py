"""Synthetic lifecycle tests; no real model/GPU or GUI."""
import io
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase,mock
from ruiki import desktop,product,product_health


class LifecycleTests(TestCase):
    def test_bounded_health_response(self):
        for payload,expected in ((b'{"status":"ok"}','READY_REPORTED'),
                                 (b'[]','UNAVAILABLE'),(b'{"status":"loading"}','UNAVAILABLE'),
                                 (b'{"status":"ok","status":"ok"}','UNAVAILABLE'),(b'x'*4097,'UNAVAILABLE')):
            with mock.patch.object(product_health.http.client,'HTTPConnection') as conn:
                obj=conn.return_value
                response=obj.getresponse.return_value
                response.status=200
                response.getheader.return_value='identity'
                response.read.return_value=payload
                result=product_health.health_report(8080)
                self.assertEqual(result['status'],expected)
                self.assertEqual(result['model_identity'],'NOT_VERIFIED')
                conn.assert_called_once_with('127.0.0.1',8080,timeout=2)
                response.read.assert_called_once_with(4097)
                obj.close.assert_called_once()

    def test_attach_does_not_start_or_stop_external_process(self):
        with mock.patch.object(product.sys,'argv',['ruiki.product','--cli']), \
                mock.patch.object(product,'health_report',return_value={'status':'READY_REPORTED'}), \
                mock.patch.object(product,'owned_model') as own, \
                mock.patch.object(product,'ProductRuntime') as runtime, \
                mock.patch('sys.stdout',io.StringIO()):
            self.assertEqual(product.main(),0)
            own.assert_not_called()
            runtime.return_value.run.assert_called_once()

    def test_unready_endpoint_does_not_enter_session(self):
        with mock.patch.object(product.sys,'argv',['ruiki.product','--cli']), \
                mock.patch.object(product,'health_report',return_value={'status':'UNAVAILABLE'}), \
                mock.patch.object(product,'ProductRuntime') as runtime, \
                mock.patch('sys.stderr',io.StringIO()):
            self.assertEqual(product.main(),2)
            runtime.return_value.run.assert_not_called()

    def test_owned_child_cleaned_up_on_ready_failure_or_session_error(self):
        for fail_ready in (True,False):
            with TemporaryDirectory() as tmp, \
                    mock.patch('scripts.diagnose_r25.verified_install',return_value=(Path(tmp)/'model.gguf',Path(tmp)/'server.exe',99,{'server_sha256':desktop.SERVER_SHA})), \
                    mock.patch('scripts.install.resources',return_value={'available_ram_bytes':12*desktop.GIB,'free_vram_bytes':6*desktop.GIB}), \
                    mock.patch('scripts.setup_windows.wait_ready',side_effect=ValueError('NOT_READY') if fail_ready else None), \
                    mock.patch.object(desktop,'port_available',return_value=True), \
                    mock.patch.object(desktop.subprocess,'Popen') as spawn, \
                    mock.patch.object(desktop,'stop_owned') as stop, \
                    mock.patch('sys.stdout',io.StringIO()):
                child=spawn.return_value
                child.poll.return_value=None
                with self.assertRaises(ValueError):
                    with desktop.owned_model(tmp):
                        self.assertFalse(fail_ready)
                        raise ValueError('SESSION_ERROR')
                stop.assert_called_once_with(child)
                self.assertFalse(spawn.call_args.kwargs['shell'])

    def test_busy_port_never_spawns_child(self):
        with TemporaryDirectory() as tmp, \
                mock.patch('scripts.diagnose_r25.verified_install',return_value=(Path(tmp)/'model.gguf',Path(tmp)/'server.exe',99,{'server_sha256':desktop.SERVER_SHA})), \
                mock.patch('scripts.install.resources',return_value={'available_ram_bytes':12*desktop.GIB,'free_vram_bytes':6*desktop.GIB}), \
                mock.patch.object(desktop,'port_available',return_value=False), \
                mock.patch.object(desktop.subprocess,'Popen') as spawn:
            with self.assertRaisesRegex(ValueError,'PORT_BUSY'):
                with desktop.owned_model(tmp):
                    self.fail('must not enter')
            spawn.assert_not_called()
