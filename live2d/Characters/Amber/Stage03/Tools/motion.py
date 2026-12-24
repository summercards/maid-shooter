"""Shared shot inventory. All animation curves live in Blender actions."""

names = {"Left": "L", "Back": "B", "Right": "R"}
clips = {
    **{k + "_" + v: n for k, n in [("Idle", 37), ("Fire", 12)] for v in names},
    "Turn_Left_Back": 55,
    "Turn_Back_Right": 55,
    "Settle_Left": 35,
    "Settle_Right": 35,
}
markers = {
    "Idle": [(1, "Anchor"), (10, "Inhale"), (14, "Tips"), (28, "Low"), (32, "Follow")],
    "Fire": [
        (1, "Anchor"),
        (2, "Prepare"),
        (3, "FX IN"),
        (4, "Peak"),
        (5, "FX OUT"),
        (6, "Follow"),
        (9, "Return"),
    ],
    "Turn": [(1, "Anchor A"), (13, "Transfer"), (28, "Cross"), (43, "Plant"), (55, "Anchor B")],
    "Settle": [
        (1, "Arrival"),
        (6, "Overshoot"),
        (12, "Arc"),
        (15, "Reverse"),
        (21, "Return"),
        (29, "Damp"),
        (35, "Rest"),
    ],
}


def angle(name):
    return (
        "L"
        if name == "Turn_Left_Back"
        else "R"
        if name == "Turn_Back_Right"
        else names[name.split("_")[-1]]
    )
