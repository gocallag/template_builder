# SPDX-License-Identifier: MIT-0

from __future__ import annotations

import os
import re
import shutil
import subprocess

import yaml


GENERATION_PATTERN = re.compile(r"^\d{4}$")


def phase_root(library_dir, image_id, profile_hash, phase):
    return os.path.join(library_dir, image_id, profile_hash, phase)


def load_artifact(library_dir, image_id, profile_hash, phase):
    root = phase_root(library_dir, image_id, profile_hash, phase)
    generations = []

    if os.path.isdir(root):
        for name in os.listdir(root):
            if GENERATION_PATTERN.match(name):
                generations.append(name)

    if not generations:
        return {"exists": False, "phase": phase, "generation": None}

    generation = sorted(generations)[-1]
    generation_root = os.path.join(root, generation)
    metadata_path = os.path.join(generation_root, "metadata.yml")
    image_path = os.path.join(generation_root, "image.qcow2")

    metadata = {}
    if os.path.isfile(metadata_path):
        with open(metadata_path, "r", encoding="utf-8") as metadata_file:
            metadata = yaml.safe_load(metadata_file) or {}

    return {
        "exists": os.path.isfile(image_path),
        "profile_hash": profile_hash,
        "phase": phase,
        "generation": generation,
        "path": image_path,
        "metadata_path": metadata_path,
        "metadata": metadata,
    }


def resolve_artifact(library_dir, image_id, profile_hash, phases):
    for phase in phases:
        artifact = load_artifact(library_dir, image_id, profile_hash, phase)
        if artifact.get("exists"):
            return artifact
    return {"exists": False, "phase": None, "generation": None}


def restore_artifact(artifact, destination):
    if not artifact.get("exists"):
        raise ValueError("Cannot restore a missing artifact")

    source = artifact["path"]
    if not os.path.isfile(source):
        raise ValueError("Artifact image does not exist: %s" % source)

    os.makedirs(os.path.dirname(destination), exist_ok=True)
    shutil.copyfile(source, destination)


def store_artifact(library_dir, image_id, profile_hash, phase, source, parent=None):
    root = phase_root(library_dir, image_id, profile_hash, phase)
    os.makedirs(root, exist_ok=True)

    generations = [
        name for name in os.listdir(root)
        if GENERATION_PATTERN.match(name) and os.path.isdir(os.path.join(root, name))
    ]
    highest = max((int(name) for name in generations), default=0)
    generation = "%04d" % (highest + 1)
    generation_root = os.path.join(root, generation)
    os.makedirs(generation_root, exist_ok=False)

    final_path = os.path.join(generation_root, "image.qcow2")
    temporary_path = final_path + ".tmp"
    metadata_path = os.path.join(generation_root, "metadata.yml")

    try:
        subprocess.run([
            "qemu-img", "convert", "-f", "qcow2", "-O", "qcow2",
            source, temporary_path,
        ], check=True)
        os.replace(temporary_path, final_path)

        metadata = {
            "artifact_version": 1,
            "profile_hash": profile_hash,
            "id": image_id,
            "phase": phase,
            "generation": generation,
            "parent": parent,
        }
        with open(metadata_path, "w", encoding="utf-8") as metadata_file:
            yaml.safe_dump(metadata, metadata_file, sort_keys=False)

        profile_root = os.path.join(library_dir, image_id, profile_hash)
        os.makedirs(profile_root, exist_ok=True)
        profile_metadata_path = os.path.join(profile_root, "metadata.yml")
        profile_metadata = {}
        if os.path.isfile(profile_metadata_path):
            with open(profile_metadata_path, "r", encoding="utf-8") as metadata_file:
                profile_metadata = yaml.safe_load(metadata_file) or {}
        profile_metadata.setdefault("latest", {})[phase] = {"generation": generation}
        profile_metadata["profile_hash"] = profile_hash
        profile_metadata["image_id"] = image_id
        with open(profile_metadata_path, "w", encoding="utf-8") as metadata_file:
            yaml.safe_dump(profile_metadata, metadata_file, sort_keys=False)

    except Exception:
        shutil.rmtree(generation_root, ignore_errors=True)
        raise

    return {
        "exists": True,
        "profile_hash": profile_hash,
        "phase": phase,
        "generation": generation,
        "path": final_path,
        "metadata_path": metadata_path,
        "metadata": metadata,
    }
