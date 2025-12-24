#!/usr/bin/env python3
"""
Simple test script for the Cominty Indicator Matching API
"""
import requests
import json
from typing import Dict, Any


API_BASE_URL = "http://127.0.0.1:8000"


def print_response(title: str, response: Dict[Any, Any]):
    """Pretty print API response"""
    print(f"\n{'='*60}")
    print(f"{title}")
    print(f"{'='*60}")
    print(json.dumps(response, indent=2))


def test_health():
    """Test health check endpoint"""
    response = requests.get(f"{API_BASE_URL}/health")
    print_response("Health Check", response.json())
    return response.status_code == 200


def test_exact_match():
    """Test exact match with same unit"""
    payload = {
        "label": "Number of employees who left the organization during the year",
        "type": "integer",
        "unit": "employees"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 1: Exact Match (Same Unit)", response.json())
    return response.status_code == 200


def test_paraphrase_match():
    """Test paraphrase match with same unit"""
    payload = {
        "label": "Employees hired during the year",
        "type": "integer",
        "unit": "employees"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 2: Paraphrase Match (Same Unit)", response.json())
    return response.status_code == 200


def test_new_indicator_different_unit():
    """Test new indicator creation with different unit"""
    payload = {
        "label": "Total carbon footprint from company operations",
        "type": "decimal",
        "unit": "tons CO2"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 3: New Indicator (Different Unit)", response.json())
    return response.status_code == 200


def test_match_without_unit():
    """Test matching without unit specified"""
    payload = {
        "label": "Does the organization have a formal diversity policy?",
        "type": "yes_no"
    }
    response = requests.post(f"{API_BASE_URL}/match", json=payload)
    print_response("Test 4: Match Without Unit", response.json())
    return response.status_code == 200


def main():
    """Run all tests"""
    print("\n" + "="*60)
    print("Cominty Indicator Matching API - Test Suite")
    print("="*60)

    tests = [
        ("Health Check", test_health),
        ("Exact Match", test_exact_match),
        ("Paraphrase Match", test_paraphrase_match),
        ("New Indicator (Different Unit)", test_new_indicator_different_unit),
        ("Match Without Unit", test_match_without_unit),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            success = test_func()
            results.append((test_name, success))
        except Exception as e:
            print(f"\n {test_name} FAILED with error: {str(e)}")
            results.append((test_name, False))

    # Summary
    print(f"\n\n{'='*60}")
    print("Test Summary")
    print(f"{'='*60}")
    for test_name, success in results:
        status = "PASSED" if success else "FAILED"
        print(f"{status}: {test_name}")

    total = len(results)
    passed = sum(1 for _, success in results if success)
    print(f"\nTotal: {passed}/{total} tests passed")


if __name__ == "__main__":
    main()
