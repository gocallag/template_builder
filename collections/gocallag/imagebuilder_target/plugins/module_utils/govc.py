from __future__ import annotations


def build_environment(params):
    return {
        "GOVC_URL": params["vcenter"],
        "GOVC_USERNAME": params["username"],
        "GOVC_PASSWORD": params["password"],
        "GOVC_DATACENTER": params["datacenter"],
        "GOVC_DATASTORE": params["datastore"],
        "GOVC_INSECURE": "1" if params["insecure"] else "0",
    }


def build_command(action, params):
    govc = params["govc_path"]

    if action == "destroy":
        return [govc, "vm.destroy", params["vm_name"]]

    if action == "import_vmdk":
        return [
            govc,
            "import.vmdk",
            "-ds",
            params["datastore"],
            "-pool",
            params["resource_pool"],
            "-folder",
            params["folder"],
            params["source_path"],
            f"{params['vm_name']}/{params['vm_name']}.vmdk",
        ]

    if action == "create_vm":
        return [
            govc,
            "vm.create",
            "-ds",
            params["datastore"],
            "-pool",
            params["resource_pool"],
            "-folder",
            params["folder"],
            "-m",
            str(params["memory_mb"]),
            "-c",
            str(params["cpu_count"]),
            "-net",
            params["network"],
            "-net.adapter",
            params["network_adapter"],
            "-disk.controller",
            params["disk_controller"],
            "-disk",
            params["disk_path"],
            "-on=false",
            params["vm_name"],
        ]

    if action == "configure_vm":
        return [
            govc,
            "vm.change",
            "-vm",
            params["vm_name"],
            "-m",
            str(params["memory_mb"]),
            "-c",
            str(params["cpu_count"]),
            "-annotation",
            params["annotation"],
        ]

    if action == "mark_template":
        return [govc, "vm.markastemplate", params["vm_name"]]

    raise ValueError(f"Unsupported govc action: {action}")


def is_missing_vm_error(stderr, stdout=""):
    message = f"{stderr}\n{stdout}".lower()
    return any(
        marker in message
        for marker in ("not found", "object not found", "no such object")
    )
