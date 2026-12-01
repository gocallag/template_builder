#!/usr/bin/python
# SPDX-License-Identifier: MIT-0

from __future__ import annotations

DOCUMENTATION = r"""
---
module: imagebuilder_vsphere
short_description: Manage vSphere template lifecycle operations through govc
options:
  action:
    type: str
    required: true
    choices: [destroy, import_vmdk, create_vm, configure_vm, mark_template]
  vcenter:
    type: str
    required: true
  username:
    type: str
    required: true
  password:
    type: str
    required: true
  datacenter:
    type: str
    required: true
  datastore:
    type: str
    required: true
  insecure:
    type: bool
    default: true
  govc_path:
    type: path
    default: govc
  vm_name:
    type: str
    required: true
  resource_pool:
    type: str
  folder:
    type: str
  source_path:
    type: path
  memory_mb:
    type: int
  cpu_count:
    type: int
  network:
    type: str
  network_adapter:
    type: str
    default: vmxnet3
  disk_controller:
    type: str
    default: pvscsi
  disk_path:
    type: str
  annotation:
    type: str
  ignore_missing:
    type: bool
    default: true
"""

EXAMPLES = r"""
- name: Import a VMDK with govc
  gocallag.imagebuilder_target.imagebuilder_vsphere:
    action: import_vmdk
    vcenter: "{{ imagebuilder_vsphere.vcenter }}"
    username: "{{ imagebuilder_vsphere.username }}"
    password: "{{ imagebuilder_vsphere.password }}"
    datacenter: "{{ imagebuilder_vsphere.datacenter }}"
    datastore: "{{ imagebuilder_vsphere.datastore }}"
    resource_pool: "{{ imagebuilder_vsphere.resource_pool }}"
    folder: "{{ imagebuilder_vsphere.folder }}"
    vm_name: "{{ imagebuilder_vsphere_vm_name }}"
    source_path: "{{ imagebuilder_vsphere_import_vmdk }}"
"""

RETURN = r"""
rc:
  description: govc process return code.
  type: int
stdout:
  description: Standard output from govc.
  type: str
stderr:
  description: Standard error from govc.
  type: str
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.gocallag.imagebuilder_target.plugins.module_utils.govc import (
    build_command,
    build_environment,
    is_missing_vm_error,
)


ACTIONS = ["destroy", "import_vmdk", "create_vm", "configure_vm", "mark_template"]


def main():
    module = AnsibleModule(
        argument_spec={
            "action": {"type": "str", "required": True, "choices": ACTIONS},
            "vcenter": {"type": "str", "required": True},
            "username": {"type": "str", "required": True},
            "password": {"type": "str", "required": True, "no_log": True},
            "datacenter": {"type": "str", "required": True},
            "datastore": {"type": "str", "required": True},
            "insecure": {"type": "bool", "default": True},
            "govc_path": {"type": "path", "default": "govc"},
            "vm_name": {"type": "str", "required": True},
            "resource_pool": {"type": "str"},
            "folder": {"type": "str"},
            "source_path": {"type": "path"},
            "memory_mb": {"type": "int"},
            "cpu_count": {"type": "int"},
            "network": {"type": "str"},
            "network_adapter": {"type": "str", "default": "vmxnet3"},
            "disk_controller": {"type": "str", "default": "pvscsi"},
            "disk_path": {"type": "str"},
            "annotation": {"type": "str"},
            "ignore_missing": {"type": "bool", "default": True},
        },
        required_if=[
            ("action", "import_vmdk", ["resource_pool", "folder", "source_path"]),
            ("action", "create_vm", ["resource_pool", "folder", "memory_mb", "cpu_count", "network", "disk_path"]),
            ("action", "configure_vm", ["memory_mb", "cpu_count", "annotation"]),
        ],
        supports_check_mode=True,
    )

    action = module.params["action"]
    if module.check_mode:
        module.exit_json(changed=False, action=action, skipped=True)

    command = build_command(action, module.params)
    environment = build_environment(module.params)
    rc, stdout, stderr = module.run_command(command, environ_update=environment)

    if rc != 0:
        if (
            action == "destroy"
            and module.params["ignore_missing"]
            and is_missing_vm_error(stderr, stdout)
        ):
            module.exit_json(changed=False, action=action, rc=rc, stdout=stdout, stderr=stderr)
        module.fail_json(
            msg=f"govc {action} failed with exit code {rc}: {stderr.strip() or stdout.strip() or 'no output'}",
            action=action,
            rc=rc,
            stdout=stdout,
            stderr=stderr,
        )

    module.exit_json(changed=True, action=action, rc=rc, stdout=stdout, stderr=stderr)


if __name__ == "__main__":
    main()
