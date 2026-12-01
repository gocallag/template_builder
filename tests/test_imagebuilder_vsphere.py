import importlib.util
import unittest
from pathlib import Path


MODULE_PATH = (
    Path(__file__).resolve().parents[1]
    / "collections/gocallag/imagebuilder_target/plugins/module_utils/govc.py"
)

spec = importlib.util.spec_from_file_location("imagebuilder_govc_utils", MODULE_PATH)
govc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(govc)


class ImagebuilderVsphereTests(unittest.TestCase):
    def setUp(self):
        self.params = {
            "govc_path": "/usr/local/bin/govc",
            "vcenter": "https://vcenter.example/sdk",
            "username": "builder@example",
            "password": "secret",
            "datacenter": "LAB",
            "datastore": "NAS",
            "insecure": True,
            "vm_name": "template-debian-13",
            "resource_pool": "/LAB/Resources",
            "folder": "/LAB/vm/Templates",
            "source_path": "/build/template-debian-13.vmdk",
            "memory_mb": 4096,
            "cpu_count": 2,
            "network": "VM Network",
            "network_adapter": "vmxnet3",
            "disk_controller": "pvscsi",
            "disk_path": "[NAS] template-debian-13/template-debian-13.vmdk",
            "annotation": "Imagebuilder template\nBuild ID: debian-13",
        }

    def test_environment_uses_govc_connection_variables(self):
        environment = govc.build_environment(self.params)

        self.assertEqual(environment["GOVC_URL"], "https://vcenter.example/sdk")
        self.assertEqual(environment["GOVC_USERNAME"], "builder@example")
        self.assertEqual(environment["GOVC_PASSWORD"], "secret")
        self.assertEqual(environment["GOVC_DATACENTER"], "LAB")
        self.assertEqual(environment["GOVC_DATASTORE"], "NAS")
        self.assertEqual(environment["GOVC_INSECURE"], "1")

    def test_import_command_uses_remote_vm_disk_path(self):
        command = govc.build_command("import_vmdk", self.params)

        self.assertEqual(command[0:2], ["/usr/local/bin/govc", "import.vmdk"])
        self.assertEqual(command[-2:], [
            "/build/template-debian-13.vmdk",
            "template-debian-13/template-debian-13.vmdk",
        ])

    def test_create_command_configures_vmware_devices(self):
        command = govc.build_command("create_vm", self.params)

        self.assertIn("pvscsi", command)
        self.assertIn("vmxnet3", command)
        self.assertIn("-on=false", command)
        self.assertEqual(command[-1], "template-debian-13")

    def test_destroy_only_swallows_missing_vm_errors(self):
        self.assertTrue(govc.is_missing_vm_error("Object not found"))
        self.assertFalse(govc.is_missing_vm_error("permission denied"))

    def test_unsupported_action_is_rejected(self):
        with self.assertRaises(ValueError):
            govc.build_command("upload_something_else", self.params)


if __name__ == "__main__":
    unittest.main()
