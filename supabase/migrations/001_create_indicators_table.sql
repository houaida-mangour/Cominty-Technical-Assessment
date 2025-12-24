#!/usr/bin/env python3
"""
Cominty Indicator Matching API - Full Test Suite
Aligned with Cominty Technical Assessment rules
"""

import requests
import json
from typing import Dict, Any

API_BASE_URL = "http://127.0.0.1:8000"


def print_response(title: str, response: Dict[Any, Any]):
    print(f"\n{'=' * 70}")
    print(title)
    print(f"{'=' * 70}")
    print(json.dumps(response, indent=2))


# 1. Health check

def test_health():
    response = requests.get(f"{API_BASE_URL}/health")
    print_response("Health Check", response.json())
    return response.status_code == 200


# 2. Exact semantic match

def test_exact_match():
    payload = {
        "label": "Number of employees who left the organization during the year",
        "type": "integer",
        "unit": "employees"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 1: Exact Match", response.json())
    return response.status_code == 200 and response.json()["matched"] is True



# 3. Paraphrase match (semantic similarity)

def test_paraphrase_match():
    payload = {
        "label": "Employees hired during the year",
        "type": "integer",
        "unit": "employees"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 2: Paraphrase Match", response.json())
    return response.status_code == 200 and response.json()["matched"] is True



# 4. Unit is NOT a hard constraint

def test_same_meaning_different_unit():
    payload = {
        "label": "Number of employees who left the organization during the year",
        "type": "integer",
        "unit": "people"  # different unit, same meaning
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 3: Same Meaning, Different Unit (Soft Signal)", response.json())
    return response.status_code == 200 and response.json()["matched"] is True



# 5. Match without unit

def test_match_without_unit():
    payload = {
        "label": "Does the organization have a formal diversity policy?",
        "type": "yes_no"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 4: Match Without Unit", response.json())
    return response.status_code == 200 and response.json()["matched"] is True



# 6. No match → new indicator

def test_new_indicator_creation():
    payload = {
        "label": "Carbon emissions from operations",
        "type": "decimal",
        "unit": "tons CO2"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 5: Low Similarity → New Indicator Created", response.json())
    return response.status_code == 200 and response.json()["matched"] is False



# 7. Persistence check (same indicator again)

def test_repeat_new_indicator():
    payload = {
        "label": "Carbon emissions from operations",
        "type": "decimal",
        "unit": "tons CO2"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 6: Repeat New Indicator → Match Existing", response.json())
    return response.status_code == 200 and response.json()["matched"] is True



# Main runner

def main():
    print("\n" + "=" * 70)
    print("Cominty Indicator Matching API - Full Test Suite")
    print("=" * 70)

    tests = [
        ("Health Check", test_health),
        ("Exact Match", test_exact_match),
        ("Paraphrase Match", test_paraphrase_match),
        ("Soft Unit Constraint", test_same_meaning_different_unit),
        ("Match Without Unit", test_match_without_unit),
        ("New Indicator Creation", test_new_indicator_creation),
        ("Persistence of New Indicator", test_repeat_new_indicator),
    ]

    results = []
    for name, func in tests:
        try:
            results.append((name, func()))
        except Exception as e:
            print(f"\n {name} FAILED: {e}")
            results.append((name, False))

    print(f"\n{'=' * 70}")
    print("Test Summary")
    print(f"{'=' * 70}")
    for name, success in results:
        print(("PASSED" if success else "FAILED") + f": {name}")

    passed = sum(1 for _, s in results if s)
    print(f"\nTotal: {passed}/{len(results)} tests passed")


if __name__ == "__main__":
    main()
