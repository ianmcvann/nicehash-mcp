import json
from copy import deepcopy
from pathlib import Path

# Paths to exclude from Main API (non-miner endpoints)
MAIN_EXCLUDE = {
    "/api/v2/accounting/depositAddress/ln",
    "/api/v2/accounting/easymining/withdrawal",
    "/api/v2/accounting/exchange/{id}/trades",
    "/api/v2/accounting/hashpower/{id}/transactions",
    "/api/v2/accounting/individual/balance",
    "/api/v2/accounting/list/virginUtxo",
    "/api/v2/accounting/select/virginUtxo",
    "/api/v2/accounting/transition/consolidation",
    "/api/v2/accounting/travelrule/transaction/data",
    "/api/v2/accounting/travelrule/vasps",
    "/api/v2/accounting/travelrule/withheldDeposit/resolve/{id}",
    "/api/v2/accounting/travelrule/withheldDeposit/resolveLightningSHW/{id}",
    "/api/v2/accounting/travelrule/withheldDeposit/resolveSHW/{id}",
    "/api/v2/public/22155d5c/42f7/11ec/81d3/0242ac130003",
    "/api/v2/public/admServiceFee/getInvoice",
    "/media",
}

# Paths to exclude from Front API
FRONT_EXCLUDE = {
    "/api/v2/enum/countries",
    "/api/v2/enum/organisationIndustry",
    "/api/v2/enum/permissions",
    "/api/v2/enum/xchCountries",
    "/api/v2/system/flags",
}

SPEC_FILES = {
    "main": "main-rest-openapi.json",
    "front": "api-front-rest-openapi.json",
    "rig": "rig-rest-openapi.json",
    "rigmanagement": "rigmanagement-rest-openapi.json",
}

EXCLUDE_MAP = {
    "main": MAIN_EXCLUDE,
    "front": FRONT_EXCLUDE,
}


def load_filtered_specs(specs_dir: Path) -> dict[str, dict]:
    """Load OpenAPI specs and filter out non-miner endpoints."""
    result = {}
    for name, filename in SPEC_FILES.items():
        with open(specs_dir / filename) as f:
            spec = json.load(f)

        excludes = EXCLUDE_MAP.get(name, set())
        if excludes:
            spec = deepcopy(spec)
            spec["paths"] = {
                path: ops
                for path, ops in spec["paths"].items()
                if path not in excludes
            }

        result[name] = spec
    return result
