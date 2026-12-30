from lib.kalshi_carbon_monthly import build_carbon_monthly_points, strike_match_to_index


def test_strike_match_to_index():
    assert strike_match_to_index("T100") == 100.0
    assert strike_match_to_index("t100p5") == 100.5
    assert strike_match_to_index("T98") == 98.0
    assert strike_match_to_index(None) is None
    assert strike_match_to_index("BAD") is None


def test_monthly_keeps_carbon_history_without_open_market(monkeypatch):
    monkeypatch.setattr(
        "lib.kalshi_carbon_monthly.fetch_settled_index_history",
        lambda _series: [{"date": "2026-11-30", "value": 101.0}],
    )
    monkeypatch.setattr(
        "lib.kalshi_carbon_monthly.kalshilib.list_all_series_markets",
        lambda *_args, **_kwargs: [],
    )

    class _Prisms:
        def hist_yoy_points(self, _company, _metric):
            return [
                {"date": "2026-10-31", "value": 99.0, "incomplete": False, "source": "carbon_arc"},
                {"date": "2026-11-30", "value": 100.5, "incomplete": False, "source": "carbon_arc"},
            ]

    pts = build_carbon_monthly_points(
        "KXCNKFT",
        atm_match=None,
        company_name="Cinemark",
        metric="foot_traffic",
        prisms=_Prisms(),
    )
    assert [p["date"] for p in pts] == ["2026-10-31", "2026-11-30"]
    assert pts[-1]["value"] == 101.0
    assert pts[-1]["source"] == "kalshi_settlement"