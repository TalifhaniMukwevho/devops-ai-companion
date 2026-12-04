from __future__ import annotations

import base64
from io import BytesIO
from typing import Iterable
from zipfile import ZIP_DEFLATED, ZipFile


METADATA_ALIASES = {
    "ApexClass": "ApexClass",
    "ApexTrigger": "ApexTrigger",
    "Flow": "Flow",
    "CustomField": "CustomField",
    "ValidationRule": "ValidationRule",
    "CustomObject": "CustomObject",
    "RecordType": "RecordType",
    "LightningComponentBundle": "LightningComponentBundle",
    "PermissionSet": "PermissionSet",
    "SharingRules": "SharingRules",
    "NamedCredential": "NamedCredential",
}


def normalize_metadata_types(metadata_types: Iterable[str]) -> list[str]:
    normalized: list[str] = []
    for metadata_type in metadata_types:
        cleaned = metadata_type.strip()
        canonical = METADATA_ALIASES.get(cleaned, cleaned)
        if canonical and canonical not in normalized:
            normalized.append(canonical)
    return sorted(normalized)


def build_package_xml(metadata_types: Iterable[str], api_version: str = "60.0") -> str:
    types = normalize_metadata_types(metadata_types)
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Package xmlns="http://soap.sforce.com/2006/04/metadata">',
    ]
    for metadata_type in types:
        lines.extend([
            "    <types>",
            "        <members>*</members>",
            f"        <name>{metadata_type}</name>",
            "    </types>",
        ])
    lines.extend([f"    <version>{api_version}</version>", "</Package>"])
    return "\n".join(lines) + "\n"


def build_metadata_inventory(metadata_types: Iterable[str]) -> str:
    types = normalize_metadata_types(metadata_types)
    lines = ["# Salesforce Metadata Inventory", ""]
    if not types:
        lines.extend(["No metadata types were identified.", ""])
        return "\n".join(lines)

    for metadata_type in types:
        lines.append(f"- {metadata_type}")
    lines.extend(["", "Planning status: Planning only; named members must be resolved before deployment."])
    return "\n".join(lines) + "\n"


def build_deployment_checklist(metadata_types: Iterable[str]) -> str:
    types = normalize_metadata_types(metadata_types)
    lines = [
        "# Salesforce Deployment Checklist",
        "",
        "- [ ] Resolve wildcard package members to exact Salesforce API names.",
        "- [ ] Back up or retrieve existing metadata for target sandboxes.",
        "- [ ] Run Apex tests and static validation.",
        "- [ ] Validate profile, permission set, sharing, and record type dependencies.",
        "- [ ] Confirm named credentials and secret values exist in the target environment.",
        "- [ ] Use Salesforce validation-only deployment before any production deployment.",
        "- [ ] Obtain explicit approval before any deployment.",
        "",
        "## Planned metadata types",
        "",
    ]
    if not types:
        lines.append("- None identified")
    else:
        lines.extend(f"- [ ] {metadata_type}" for metadata_type in types)
    return "\n".join(lines) + "\n"


def build_package_zip(metadata_types: Iterable[str], api_version: str = "60.0") -> dict:
    types = normalize_metadata_types(metadata_types)
    package_xml = build_package_xml(types, api_version)
    inventory = build_metadata_inventory(types)
    checklist = build_deployment_checklist(types)

    buffer = BytesIO()
    with ZipFile(buffer, mode="w", compression=ZIP_DEFLATED) as archive:
        archive.writestr("package.xml", package_xml)
        archive.writestr("metadata-inventory.md", inventory)
        archive.writestr("deployment-checklist.md", checklist)

    zip_bytes = buffer.getvalue()
    return {
        "status": "generated",
        "metadata_types": types,
        "api_version": api_version,
        "zip_base64": base64.b64encode(zip_bytes).decode("ascii"),
        "zip_size_bytes": len(zip_bytes),
        "files": ["package.xml", "metadata-inventory.md", "deployment-checklist.md"],
        "package_xml": package_xml,
        "metadata_inventory": inventory,
        "deployment_checklist": checklist,
    }
