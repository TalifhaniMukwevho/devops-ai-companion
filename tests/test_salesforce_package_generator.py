import base64
from zipfile import ZipFile
from io import BytesIO

from devops_ai_companion.salesforce_package_generator import (
    build_deployment_checklist,
    build_metadata_inventory,
    build_package_xml,
    build_package_zip,
    normalize_metadata_types,
)


def test_normalize_metadata_types_sorts_and_deduplicates():
    assert normalize_metadata_types(["Flow", "ApexClass", "Flow", " "]) == ["ApexClass", "Flow"]


def test_build_package_xml_contains_sfdc_namespace_and_types():
    xml = build_package_xml(["Flow", "ApexClass"])

    assert 'xmlns="http://soap.sforce.com/2006/04/metadata"' in xml
    assert "<members>*</members>" in xml
    assert "<name>ApexClass</name>" in xml
    assert "<name>Flow</name>" in xml
    assert "<version>60.0</version>" in xml


def test_inventory_and_checklist_include_metadata_and_safety_controls():
    inventory = build_metadata_inventory(["ApexClass", "PermissionSet"])
    checklist = build_deployment_checklist(["ApexClass", "PermissionSet"])

    assert "- ApexClass" in inventory
    assert "- PermissionSet" in inventory
    assert "- [ ] Resolve wildcard package members" in checklist
    assert "explicit approval before any deployment" in checklist


def test_package_zip_contains_planning_documents():
    result = build_package_zip(["Flow", "ApexClass"])

    assert result["status"] == "generated"
    assert result["metadata_types"] == ["ApexClass", "Flow"]

    zip_bytes = base64.b64decode(result["zip_base64"])
    with ZipFile(BytesIO(zip_bytes)) as archive:
        names = set(archive.namelist())
        assert names == {"package.xml", "metadata-inventory.md", "deployment-checklist.md"}
        assert b"<name>Flow</name>" in archive.read("package.xml")
