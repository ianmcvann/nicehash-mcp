import json
from pathlib import Path

import pytest
from nicehash_mcp.specs import load_filtered_specs

SPECS_DIR = Path(__file__).parent.parent / "openapi-specs"


def test_main_spec_excludes_exchange_trades():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/exchange/{id}/trades" not in main_paths


def test_main_spec_excludes_travel_rule():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    travel_paths = [p for p in main_paths if "travelrule" in p]
    assert travel_paths == []


def test_main_spec_excludes_virgin_utxo():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/list/virginUtxo" not in main_paths
    assert "/api/v2/accounting/select/virginUtxo" not in main_paths


def test_main_spec_keeps_balances():
    specs = load_filtered_specs(SPECS_DIR)
    main_paths = specs["main"]["paths"]
    assert "/api/v2/accounting/accounts2" in main_paths


def test_front_spec_excludes_enums():
    specs = load_filtered_specs(SPECS_DIR)
    front_paths = specs["front"]["paths"]
    assert "/api/v2/enum/countries" not in front_paths
    assert "/api/v2/enum/permissions" not in front_paths


def test_front_spec_keeps_time():
    specs = load_filtered_specs(SPECS_DIR)
    front_paths = specs["front"]["paths"]
    assert "/api/v2/time" in front_paths


def test_rig_spec_loaded_fully():
    specs = load_filtered_specs(SPECS_DIR)
    rig_paths = specs["rig"]["paths"]
    assert "/api/v2/mining/rigs2" in rig_paths
    assert "/api/v2/mining/rigs/activeWorkers" in rig_paths


def test_all_four_specs_loaded():
    specs = load_filtered_specs(SPECS_DIR)
    assert set(specs.keys()) == {"main", "front", "rig", "rigmanagement"}
