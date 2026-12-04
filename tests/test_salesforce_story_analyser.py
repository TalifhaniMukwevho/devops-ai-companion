from devops_ai_companion.salesforce_story_analyser import analyse_user_story, html_to_text


def test_analyser_extracts_acceptance_criteria_and_salesforce_metadata():
    work_item = {
        "id": 101,
        "fields": {
            "System.Title": "Create Account record when an approval completes",
            "System.WorkItemType": "User Story",
            "System.Description": "As a sales user, I want to create an Account so that records are complete.",
            "Microsoft.VSTS.Common.AcceptanceCriteria": "<p>Given an approved request</p><p>When it completes</p><p>Then an Account record is created</p>",
        },
    }

    result = analyse_user_story(work_item)

    assert result["status"] == "analysed"
    assert result["missing_requirements"] == []
    assert "CustomObject" in result["salesforce_metadata"]


def test_analyser_reports_missing_description_and_acceptance_criteria():
    work_item = {
        "id": 102,
        "fields": {
            "System.Title": "Improve Opportunity flow",
            "System.WorkItemType": "User Story",
        },
    }

    result = analyse_user_story(work_item)

    assert "A description of the desired Salesforce behaviour" in result["missing_requirements"]
    assert "Acceptance criteria" in result["missing_requirements"]


def test_analyser_suggests_negative_and_performance_criteria():
    work_item = {
        "id": 103,
        "fields": {
            "System.Title": "Bulk Opportunity integration",
            "System.Description": "As an administrator, I want a bulk REST integration for 1000 Opportunities.",
            "Microsoft.VSTS.Common.AcceptanceCriteria": "The process must handle invalid requests.",
        },
    }

    result = analyse_user_story(work_item)

    assert any("measurable" in item.lower() for item in result["improvements"])
    assert "ApexClass" in result["salesforce_metadata"]
    assert "NamedCredential" in result["salesforce_metadata"]


def test_html_to_text_removes_markup_and_decodes_entities():
    assert html_to_text("<p>One &amp; two</p><br/>Three") == "One & two\nThree"
