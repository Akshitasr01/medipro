"""Tests for the Insurance agent tools."""

import json

import pytest

from app.agents.insurance.tools import compare_bill_to_discharge


@pytest.mark.asyncio
async def test_compare_bill_flags_undocumented():
    result_raw = await compare_bill_to_discharge.ainvoke({
        "bill_line_items": [
            {"description": "Cardiac catheterization", "charges": 25000},
            {"description": "MRI Brain", "charges": 15000},
        ],
        "documented_procedures": ["Cardiac catheterization"],
    })
    result = json.loads(result_raw)

    assert result["total_items_reviewed"] == 2
    assert result["total_flags"] >= 1
    # MRI Brain was not documented
    undocumented = [f for f in result["flags"] if f["issue"] == "not_documented"]
    assert any("MRI" in f["item"] for f in undocumented)


@pytest.mark.asyncio
async def test_compare_bill_flags_duplicates():
    result_raw = await compare_bill_to_discharge.ainvoke({
        "bill_line_items": [
            {"description": "Blood test", "charges": 500},
            {"description": "Blood test", "charges": 500},
        ],
        "documented_procedures": ["Blood test"],
    })
    result = json.loads(result_raw)

    duplicates = [f for f in result["flags"] if f["issue"] == "possible_duplicate"]
    assert len(duplicates) == 1


@pytest.mark.asyncio
async def test_compare_bill_no_issues():
    result_raw = await compare_bill_to_discharge.ainvoke({
        "bill_line_items": [
            {"description": "X-ray chest", "charges": 1000},
        ],
        "documented_procedures": ["X-ray chest"],
    })
    result = json.loads(result_raw)

    assert result["total_flags"] == 0
