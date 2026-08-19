import pytest

from doctk.errors import RangeError
from doctk.ranges import PageSpan, parse_page_ranges, resolve_page_ranges


class TestParsePageRanges:
    def test_single_page(self):
        assert parse_page_ranges("1") == [PageSpan(1, 1)]

    def test_closed_range(self):
        assert parse_page_ranges("1-5") == [PageSpan(1, 5)]

    def test_open_end(self):
        assert parse_page_ranges("8-end") == [PageSpan(8, "end")]

    def test_end_alone(self):
        assert parse_page_ranges("end") == [PageSpan("end", "end")]

    def test_comma_separated(self):
        assert parse_page_ranges("1-3,8-10") == [
            PageSpan(1, 3),
            PageSpan(8, 10),
        ]

    def test_spaces_around_commas(self):
        assert parse_page_ranges("1-3, 8-end") == [
            PageSpan(1, 3),
            PageSpan(8, "end"),
        ]

    def test_mixed_single_and_ranges(self):
        assert parse_page_ranges("1,3-5,end") == [
            PageSpan(1, 1),
            PageSpan(3, 5),
            PageSpan("end", "end"),
        ]

    def test_rejects_empty(self):
        with pytest.raises(RangeError, match="empty"):
            parse_page_ranges("")

    def test_rejects_whitespace_only(self):
        with pytest.raises(RangeError, match="empty"):
            parse_page_ranges("   ")

    def test_rejects_zero(self):
        with pytest.raises(RangeError, match="1-based"):
            parse_page_ranges("0")

    def test_rejects_zero_in_range(self):
        with pytest.raises(RangeError, match="1-based"):
            parse_page_ranges("0-5")

    def test_rejects_inverted(self):
        with pytest.raises(RangeError, match="start .* after end"):
            parse_page_ranges("5-2")

    def test_rejects_triple(self):
        with pytest.raises(RangeError, match="not a valid"):
            parse_page_ranges("1-3-5")

    def test_rejects_garbage(self):
        with pytest.raises(RangeError, match="not a valid"):
            parse_page_ranges("abc")

    def test_rejects_trailing_comma(self):
        with pytest.raises(RangeError, match="empty"):
            parse_page_ranges("1-5,")


class TestResolvePageRanges:
    def test_closed_range_unchanged(self):
        assert resolve_page_ranges([PageSpan(1, 5)], 10) == [PageSpan(1, 5)]

    def test_end_token_becomes_last_page(self):
        assert resolve_page_ranges([PageSpan(8, "end")], 12) == [PageSpan(8, 12)]

    def test_end_alone_is_last_page(self):
        assert resolve_page_ranges([PageSpan("end", "end")], 7) == [PageSpan(7, 7)]

    def test_rejects_start_past_page_count(self):
        with pytest.raises(RangeError, match="12"):
            resolve_page_ranges([PageSpan(12, "end")], 10)

    def test_rejects_end_past_page_count(self):
        with pytest.raises(RangeError, match="10"):
            resolve_page_ranges([PageSpan(1, 11)], 10)

    def test_rejects_zero_page_document(self):
        with pytest.raises(RangeError, match="no pages"):
            resolve_page_ranges([PageSpan(1, 1)], 0)
