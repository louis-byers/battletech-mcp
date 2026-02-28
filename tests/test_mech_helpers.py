"""Unit tests for BattleMech tool helper functions."""


from sarna_mcp.tools.mech import _parse_armament, _split_manufacturers


class TestSplitManufacturers:
    def test_single_manufacturer(self):
        assert _split_manufacturers("Defiance Industries") == [
            "Defiance Industries"]

    def test_two_manufacturers(self):
        result = _split_manufacturers("Defiance Industries----Various")
        assert result == ["Defiance Industries", "Various"]

    def test_three_manufacturers(self):
        result = _split_manufacturers(
            "Defiance Industries----Various----Kallon Industries")
        assert result == ["Defiance Industries",
                          "Various", "Kallon Industries"]

    def test_strips_whitespace_around_parts(self):
        result = _split_manufacturers("  Defiance  ----  Various  ")
        assert result == ["Defiance", "Various"]

    def test_empty_parts_excluded(self):
        # Leading/trailing ---- shouldn't produce empty strings
        result = _split_manufacturers("----Defiance----")
        assert result == ["Defiance"]

    def test_empty_string(self):
        assert _split_manufacturers("") == []


class TestParseArmament:
    def test_single_weapon(self):
        assert _parse_armament("* 1x AC/20") == ["1x AC/20"]

    def test_multiple_weapons(self):
        raw = "* 1x AC/20\n* 1x LRM-20\n* 1x SRM-4\n* 3x Medium Laser"
        result = _parse_armament(raw)
        assert result == ["1x AC/20", "1x LRM-20",
                          "1x SRM-4", "3x Medium Laser"]

    def test_strips_bullet_asterisk(self):
        result = _parse_armament("* PPC")
        assert result == ["PPC"]

    def test_skips_blank_lines(self):
        raw = "* AC/20\n\n* LRM-20"
        result = _parse_armament(raw)
        assert result == ["AC/20", "LRM-20"]

    def test_empty_string(self):
        assert _parse_armament("") == []

    def test_no_bullets(self):
        # Plain text without * markers should still be returned
        result = _parse_armament("AC/20\nLRM-20")
        assert result == ["AC/20", "LRM-20"]
