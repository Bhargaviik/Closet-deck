"""Tests for tools/utm_builder.py."""

import csv

import pytest

import utm_builder as ub

BASE = "https://closet-deck.streamlit.app/"


def good(**overrides):
    values = dict(base_url=BASE, source="linkedin", medium="social",
                  campaign="2026-12-launch", content="post-a")
    values.update(overrides)
    return ub.build_url(**values)


def test_builds_expected_link():
    assert good() == (BASE + "?utm_source=linkedin&utm_medium=social"
                      "&utm_campaign=2026-12-launch&utm_content=post-a")


def test_content_is_optional():
    assert "utm_content" not in good(content=None)


def test_existing_query_is_kept():
    url = good(base_url=BASE + "?lang=de")
    assert url.startswith(BASE + "?lang=de&utm_source=linkedin")


@pytest.mark.parametrize("overrides", [
    {"source": "LinkedIn"},                  # capital letters
    {"source": "tiktok"},                    # not in the fixed list
    {"medium": "Social Media"},              # space and capitals
    {"medium": "paid"},                      # not in the fixed list
    {"campaign": "launch"},                  # missing year and month
    {"campaign": "2026-13-launch"},          # month 13
    {"campaign": "2026-1-launch"},           # month needs two digits
    {"campaign": "2026-12-Launch"},          # capital
    {"campaign": "2026-12-my launch"},       # space
    {"campaign": "2026-12-" + "a" * 25},     # short name too long
    {"content": "Post A"},                   # space and capitals
    {"content": "post_a"},                   # underscore not allowed
    {"content": "a" * 41},                   # too long
    {"base_url": "closet-deck.streamlit.app"},                       # no https://
    {"base_url": BASE + "?utm_source=old"},                          # already tagged
])
def test_rule_breakers_are_rejected(overrides):
    with pytest.raises(ValueError):
        good(**overrides)


def test_all_problems_are_listed_together():
    with pytest.raises(ValueError) as problem:
        good(source="TikTok", medium="paid", campaign="x")
    assert str(problem.value).count("\n") >= 2


def test_cli_prints_link_and_returns_0(capsys):
    code = ub.main(["--url", BASE, "--source", "github", "--medium", "referral",
                    "--campaign", "2026-12-launch", "--content", "readme"])
    assert code == 0
    assert capsys.readouterr().out.strip().startswith(BASE + "?utm_source=github")


def test_cli_rejects_bad_value_and_builds_nothing(capsys, tmp_path):
    register = tmp_path / "register.csv"
    code = ub.main(["--url", BASE, "--source", "TikTok", "--medium", "social",
                    "--campaign", "2026-12-launch", "--register", "--register-file", str(register)])
    assert code == 2
    assert capsys.readouterr().out == ""
    assert not register.exists()


def test_register_writes_header_once_and_skips_duplicates(tmp_path):
    register = tmp_path / "register.csv"
    args = ["--url", BASE, "--source", "instagram", "--medium", "bio-link",
            "--campaign", "2026-12-launch", "--content", "bio", "--register",
            "--register-file", str(register), "--note", "first link"]
    assert ub.main(args) == 0
    assert ub.main(args) == 0                  # same link again: not added twice
    with open(register, newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert len(rows) == 1
    assert rows[0]["utm_source"] == "instagram" and rows[0]["note"] == "first link"
    assert list(rows[0]) == ub.REGISTER_COLUMNS
