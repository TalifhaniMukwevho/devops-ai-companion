from __future__ import annotations

import re
from html import unescape
from typing import Any


SALESFORCE_METADATA = (
    (re.compile(r"\b(apex|trigger|batch|queueable|schedul(e|uler)|future method)\b", re.I), "ApexClass", "ApexTrigger"),
    (re.compile(r"\b(flow|approval process|schedule triggered flow)\b", re.I), "Flow", None),
    (re.compile(r"\b(validation rule|formula field|roll-up summary|cross-object)\b", re.I), "CustomField", "ValidationRule"),
    (re.compile(r"\b(account|contact|opportunity|lead|case|custom object|record type)\b", re.I), "CustomObject", "RecordType"),
    (re.compile(r"\b(lwc|lightning web component|aura|screen)\b", re.I), "LightningComponentBundle", None),
    (re.compile(r"\b(permission set|profile|sharing|crud|field[- ]level security)\b", re.I), "PermissionSet", "SharingRules"),
    (re.compile(r"\b(rest|integration|callout|named credential|oauth|webhook)\b", re.I), "ApexClass", "NamedCredential"),
)


def html_to_text(value: Any) -> str:
    if not isinstance(value, str):
        return ""
    text = re.sub(r"<(?:br|p|/p|li|/li|div|/div)>", "\n", value, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return unescape(text).replace("\xa0", " ").strip()


def analyse_user_story(work_item: dict[str, Any]) -> dict[str, Any]:
    fields = work_item.get("fields") if isinstance(work_item.get("fields"), dict) else work_item
    title = str(fields.get("System.Title", fields.get("title", ""))).strip()
    description = html_to_text(fields.get("System.Description", fields.get("description", "")))
    acceptance = html_to_text(
        fields.get("Microsoft.VSTS.Common.AcceptanceCriteria", fields.get("acceptance_criteria", ""))
    )
    story_type = str(fields.get("System.WorkItemType", fields.get("work_item_type", "User Story")))

    combined = f"{title}\n{description}\n{acceptance}"
    missing: list[str] = []
    improvements: list[str] = []

    if not title:
        missing.append("A clear user story title")
    if not description:
        missing.append("A description of the desired Salesforce behaviour")
    if not acceptance:
        missing.append("Acceptance criteria")
    if acceptance and not re.search(r"(?:given|when|then|verify|ensure|should|must)", acceptance, re.I):
        improvements.append("Make acceptance criteria measurable using Given/When/Then or explicit verification statements.")
    if not re.search(r"\b(as (a|an)|so that|because|i want|user)\b", description, re.I):
        improvements.append("Explain the user role and business value in the description.")
    if re.search(r"(?:error|exception|failure|invalid|unauthori[zs]ed)", combined, re.I):
        if not re.search(r"(?:error|exception|failure|invalid)", acceptance, re.I):
            improvements.append("Add negative-path or error-handling acceptance criteria.")
    if re.search(r"\b(large|many|bulk|scalable|performance|fast|asynchronous)\b", combined, re.I):
        if not re.search(r"(?:record|limit|second|minute|hour|100|1000)", acceptance, re.I):
            improvements.append("Define a measurable volume or performance threshold.")

    metadata: list[str] = []
    for pattern, primary, secondary in SALESFORCE_METADATA:
        if pattern.search(combined):
            if primary not in metadata:
                metadata.append(primary)
            if secondary and secondary not in metadata:
                metadata.append(secondary)

    return {
        "status": "analysed",
        "work_item": {
            "id": work_item.get("id"),
            "title": title,
            "type": story_type,
        },
        "missing_requirements": missing,
        "improvements": improvements,
        "salesforce_metadata": sorted(metadata),
    }
