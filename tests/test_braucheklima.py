from portasplit_monitor.braucheklima import available_cool_dealers, parse_cool_availabilities


def test_parse_cool_availabilities_from_public_page_text() -> None:
    sample = """
    Bauhaus Online
    Direkte Online-Verfügbarkeit bei BAUHAUS
    Portasplit
    Nicht verfügbar 749,00 €
    Portasplit Cool
    1x verfügbar 599,00 €
    Universalhalterung
    Nicht verfügbar 69,00 €
    Toom Online
    Direkte Online-Verfügbarkeit bei TOOM
    Portasplit Cool
    Nicht verfügbar 729,00 €
    """

    rows = parse_cool_availabilities(sample)

    assert [row.dealer for row in rows] == ["Bauhaus Online", "Toom Online"]
    assert rows[0].is_available
    assert rows[0].price == "599,00 €"
    assert not rows[1].is_available
    assert [row.dealer for row in available_cool_dealers(sample)] == ["Bauhaus Online"]
