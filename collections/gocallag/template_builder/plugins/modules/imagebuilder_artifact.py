#!/usr/bin/python
# SPDX-License-Identifier: MIT-0

from __future__ import annotations

DOCUMENTATION = r"""
---
module: imagebuilder_artifact
short_description: Resolve, restore, and store imagebuilder artifacts
options:
  action:
    type: str
    required: true
    choices: [resolve, restore, store]
  library_dir:
    type: path
    required: true
  image_id:
    type: str
    required: true
  profile_hash:
    type: str
    required: true
  phase:
    type: str
    choices: [base, patched, hardened]
  candidate_phases:
    type: list
    elements: str
    choices: [base, patched, hardened]
  source:
    type: path
  destination:
    type: path
  parent:
    type: dict
"""

EXAMPLES = r"""
- name: Resolve latest hardened artifact
  gocallag.template_builder.imagebuilder_artifact:
    action: resolve
    library_dir: /library
    image_id: debian-13
    profile_hash: "{{ imagebuilder_profile_hash }}"
    phase: hardened
"""

RETURN = r"""
artifact:
  description: Resolved or stored artifact details.
  type: dict
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.gocallag.template_builder.plugins.module_utils.artifact import (
    load_artifact,
    resolve_artifact,
    restore_artifact,
    store_artifact,
)


def main():
    module = AnsibleModule(
        argument_spec={
            "action": {"type": "str", "required": True, "choices": ["resolve", "restore", "store"]},
            "library_dir": {"type": "path", "required": True},
            "image_id": {"type": "str", "required": True},
            "profile_hash": {"type": "str", "required": True},
            "phase": {"type": "str", "choices": ["base", "patched", "hardened"]},
            "candidate_phases": {"type": "list", "elements": "str", "choices": ["base", "patched", "hardened"]},
            "source": {"type": "path"},
            "destination": {"type": "path"},
            "parent": {"type": "dict"},
        },
        required_if=[
            ("action", "restore", ["phase", "destination"]),
            ("action", "store", ["phase", "source"]),
        ],
        supports_check_mode=True,
    )

    action = module.params["action"]

    try:
        if action == "resolve":
            candidate_phases = module.params["candidate_phases"]
            if candidate_phases:
                artifact = resolve_artifact(
                    module.params["library_dir"],
                    module.params["image_id"],
                    module.params["profile_hash"],
                    candidate_phases,
                )
            elif module.params["phase"]:
                artifact = load_artifact(
                    module.params["library_dir"],
                    module.params["image_id"],
                    module.params["profile_hash"],
                    module.params["phase"],
                )
            else:
                module.fail_json(msg="resolve requires phase or candidate_phases")
            module.exit_json(changed=False, artifact=artifact)

        if action == "restore":
            artifact = load_artifact(
                module.params["library_dir"],
                module.params["image_id"],
                module.params["profile_hash"],
                module.params["phase"],
            )
            if not artifact["exists"]:
                module.fail_json(msg="Artifact is missing", artifact=artifact)
            if not module.check_mode:
                restore_artifact(artifact, module.params["destination"])
            module.exit_json(changed=True, artifact=artifact)

        artifact = store_artifact(
            module.params["library_dir"],
            module.params["image_id"],
            module.params["profile_hash"],
            module.params["phase"],
            module.params["source"],
            module.params["parent"],
        ) if not module.check_mode else {"exists": False, "check_mode": True}
        module.exit_json(changed=not module.check_mode, artifact=artifact)

    except Exception as exc:
        module.fail_json(msg=str(exc))


if __name__ == "__main__":
    main()
