from lib.kalshi_carbon_monthly import strike_match_to_index


def test_strike_match_to_index():
    assert strike_match_to_index("T100") == 100.0
    assert strike_match_to_index("t100p5") == 100.5
    assert strike_match_to_index("T98") == 98.0
    assert strike_match_to_index(None) is None
    assert strike_match_to_index("BAD") is None