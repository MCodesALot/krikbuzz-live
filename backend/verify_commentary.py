from types import SimpleNamespace

from app.services.commentary_service import (
    initialize_commentary_templates,
    generate_commentary,
    commentary_ai_ready,
)


def main():
    print("Initializing AI commentary phrases...")

    success = initialize_commentary_templates()

    print("AI initialization:", success)
    print("AI commentary ready:", commentary_ai_ready())

    outcomes = [
        ("Dot ball", 0, "none", False, 0),
        ("Single", 1, "none", False, 0),
        ("Double", 2, "none", False, 0),
        ("Triple", 3, "none", False, 0),
        ("Four", 4, "none", False, 0),
        ("Six", 6, "none", False, 0),
        ("Wicket", 0, "none", True, 0),
        ("Wide", 0, "wide", False, 1),
        ("No-ball", 0, "no_ball", False, 1),
    ]

    print("\nTesting all nine delivery outcomes:\n")

    for seq, outcome in enumerate(outcomes, start=1):
        name, runs, extra_type, is_wicket, extras = outcome

        ball = SimpleNamespace(
            seq=seq,
            over=5,
            ball_number=2,
            batting_team="Bengaluru",
            runs=runs,
            extras=extras,
            extra_type=extra_type,
            is_wicket=is_wicket,
            total_runs=100 + runs + extras,
            total_wickets=2 + int(is_wicket),
        )

        commentary = generate_commentary(ball)

        expected_score = (
            f"{ball.total_runs}/{ball.total_wickets}"
        )

        assert commentary
        assert expected_score in commentary
        assert "Bengaluru" in commentary
        assert commentary.startswith("4.2:")

        print(f"[PASS] {name}: {commentary}")

    print("\nAll nine commentary outcomes passed.")

    if success:
        print("AI phrase initialization verified.")
    else:
        print("Deterministic fallback verified.")
        print("AI initialization requires investigation.")


if __name__ == "__main__":
    main()