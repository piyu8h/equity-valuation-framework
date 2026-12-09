"""The five Stage 5 test scenarios (design doc Part C), loaded from the practice-case file
so the tests and the in-app practice cases can never drift apart."""
from evf.examples import load_examples

EXAMPLES = load_examples("reading17")

SCENARIO_1_MATURE_DIVIDEND = EXAMPLES["s1"]["facts"]
SCENARIO_2_HIGH_GROWTH = EXAMPLES["s2"]["facts"]
SCENARIO_3_CONGLOMERATE = EXAMPLES["s3"]["facts"]
SCENARIO_4_DISTRESSED = EXAMPLES["s4"]["facts"]
SCENARIO_5_CONTROL_ACQUISITION = EXAMPLES["s5"]["facts"]

# Expected results from design doc Part C: method -> (verdict, (C, D, P) or None)
EXPECTED = {
    "s1": (SCENARIO_1_MATURE_DIVIDEND, {
        "ddm": ("primary", (4, 2, 1)), "fcfe": ("supporting", (3, 2, 1)), "fcff": ("supporting", (2, 2, 0)),
        "multiples": ("supporting", (1, 1, 1)), "ri": ("supporting", (0, 2, 0)),
        "asset_based": ("caution", (-3, -2, 0)), "sotp": ("not_appropriate", None),
        "liquidation": ("not_appropriate", None)}),
    "s2": (SCENARIO_2_HIGH_GROWTH, {
        "fcff": ("primary", (2, 1, 0)), "ri": ("supporting", (0, 2, 0)), "multiples": ("supporting", (0, 1, 1)),
        "fcfe": ("caution", (-1, 1, 1)), "asset_based": ("caution", (-3, -2, 0)),
        "ddm": ("not_appropriate", None), "sotp": ("not_appropriate", None), "liquidation": ("not_appropriate", None)}),
    "s3": (SCENARIO_3_CONGLOMERATE, {
        "sotp": ("primary", (3, 2, 1)), "ddm": ("supporting", (3, 1, 1)), "fcfe": ("supporting", (2, 1, 1)),
        "fcff": ("supporting", (1, 1, 0)), "ri": ("supporting", (0, 2, 0)), "asset_based": ("supporting", (1, 0, 0)),
        "multiples": ("caution", (0, -1, 1)), "liquidation": ("not_appropriate", None)}),
    "s4": (SCENARIO_4_DISTRESSED, {
        "liquidation": ("primary", (3, 1, 1)), "asset_based": ("supporting", (2, 0, 1)),
        "fcff": ("caution", (-1, 0, -1)), "fcfe": ("caution", (-5, 0, 0)), "multiples": ("caution", (0, -1, 0)),
        "ri": ("need_info", None), "ddm": ("not_appropriate", None), "sotp": ("not_appropriate", None)}),
    "s5": (SCENARIO_5_CONTROL_ACQUISITION, {
        "fcff": ("primary", (3, 2, 3)), "fcfe": ("supporting", (2, 2, 1)), "ri": ("supporting", (1, 2, 0)),
        "multiples": ("supporting", (1, 1, 1)), "asset_based": ("caution", (-1, -2, 0)),
        "ddm": ("not_appropriate", None), "sotp": ("not_appropriate", None), "liquidation": ("not_appropriate", None)}),
}
