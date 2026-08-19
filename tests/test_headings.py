import pytest

from doctk.errors import DuplicateHeading, HeadingNotFound
from doctk.headings import (
    find_heading_span,
    list_body_headings,
    normalize_heading,
)
from helpers import make_lab_manual


class TestNormalizeHeading:
    def test_collapses_whitespace_and_case(self):
        assert normalize_heading("  Experiment   3 ") == "experiment 3"


class TestListBodyHeadings:
    def test_skips_toc_and_index_entries(self):
        doc = make_lab_manual()
        titles = [hit.text for hit in list_body_headings(doc)]
        assert titles.count("Experiment 3") == 1
        assert titles == [
            "Experiment 1",
            "Experiment 2",
            "Experiment 3",
            "Materials",
            "Experiment 4",
        ]

    def test_records_outline_levels(self):
        doc = make_lab_manual()
        levels = {hit.text: hit.level for hit in list_body_headings(doc)}
        assert levels["Experiment 3"] == 0
        assert levels["Materials"] == 1


class TestFindHeadingSpan:
    def test_extracts_until_next_same_level_heading(self):
        doc = make_lab_manual()
        span = find_heading_span(doc, "Experiment 3")
        texts = [block_text(el) for el in span.elements]
        joined = "\n".join(t for t in texts if t)
        assert "Experiment 3" in joined
        assert "Materials" in joined
        assert "Beaker and flask." in joined
        assert "Procedure text." in joined
        assert "Item" in joined
        assert "Experiment 4" not in joined
        assert "Intro four." not in joined
        assert "Intro two." not in joined

    def test_ignores_toc_when_matching(self):
        doc = make_lab_manual()
        span = find_heading_span(doc, "Experiment 3")
        assert any(block_text(el) == "Experiment 3" for el in span.elements)
        assert span.hit.level == 0

    def test_case_insensitive_match(self):
        doc = make_lab_manual()
        span = find_heading_span(doc, "experiment 3")
        assert span.hit.text == "Experiment 3"

    def test_does_not_match_prefix(self):
        doc = make_lab_manual()
        with pytest.raises(HeadingNotFound, match="Experiment 31"):
            find_heading_span(doc, "Experiment 31")

    def test_missing_heading(self):
        doc = make_lab_manual()
        with pytest.raises(HeadingNotFound, match="Appendix"):
            find_heading_span(doc, "Appendix")

    def test_duplicate_requires_nth(self):
        doc = make_lab_manual(duplicate_experiment_3=True)
        with pytest.raises(DuplicateHeading, match="--nth"):
            find_heading_span(doc, "Experiment 3")

    def test_nth_selects_duplicate(self):
        doc = make_lab_manual(duplicate_experiment_3=True)
        first = find_heading_span(doc, "Experiment 3", nth=1)
        second = find_heading_span(doc, "Experiment 3", nth=2)
        first_text = "\n".join(block_text(el) for el in first.elements)
        second_text = "\n".join(block_text(el) for el in second.elements)
        assert "Beaker and flask." in first_text
        assert "A second write-up." not in first_text
        assert "A second write-up." in second_text
        assert "Beaker and flask." not in second_text

    def test_nth_out_of_range(self):
        doc = make_lab_manual()
        with pytest.raises(HeadingNotFound, match="nth"):
            find_heading_span(doc, "Experiment 3", nth=2)


def block_text(element) -> str:
    texts = element.xpath(".//w:t")
    return "".join(node.text or "" for node in texts)
