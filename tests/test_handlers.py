import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests" / "fixtures"
sys.path.insert(0, str(ROOT / "src"))

from github_action_toolkit import JobSummary  # noqa: E402

import main  # noqa: E402
import pytest_cov_report_handler as cov  # noqa: E402
import pytest_results_handler as results  # noqa: E402


# ---------- pytest results ----------

def test_mixed_results_counts():
    r = results.parse_pytest_xml(FIXTURES / "mixed-results.xml")
    assert r["total_tests"] == 4
    assert r["passed_tests"] == 1  # the skipped test must not count as passed
    assert r["failed_tests"] == 1
    assert r["errors"] == 1
    assert r["skipped_tests"] == 1
    assert not results.is_passed(r)
    by_name = {tc["name"]: tc for tc in r["test_cases"]}
    assert by_name["test_mixed.test_skipped"]["result"] == "skipped"
    assert by_name["test_mixed.test_skipped"]["message"] == "not ready yet"
    assert "AssertionError" in by_name["test_mixed.test_divide_wrong"]["details"]


def test_passing_results():
    r = results.parse_pytest_xml(FIXTURES / "passing-results.xml")
    assert (r["total_tests"], r["passed_tests"], r["failed_tests"], r["errors"], r["skipped_tests"]) == (2, 2, 0, 0, 0)
    assert results.is_passed(r)


def test_failure_without_text_or_attributes(tmp_path):
    # Older code crashed on a <failure> with no body and on a testcase with no classname/time.
    xml = tmp_path / "r.xml"
    xml.write_text(
        '<testsuite><testcase name="a"><failure message="boom"/></testcase>'
        '<testcase name="b"><error/></testcase></testsuite>'
    )
    r = results.parse_pytest_xml(xml)
    assert r["failed_tests"] == 1 and r["errors"] == 1 and r["passed_tests"] == 0
    assert r["test_cases"][0]["name"] == "a"
    assert r["test_cases"][0]["duration"] == 0.0
    html = results.generate_summary(r, JobSummary()).stringify()
    assert "boom" in html


def test_results_summary_escapes_html_and_collapses_details():
    r = results.parse_pytest_xml(FIXTURES / "mixed-results.xml")
    html = results.generate_summary(r, JobSummary(), show_passing_test_cases=True).stringify()
    assert "2 of 4 tests failed" in html
    assert "<b>exploded</b>" not in html  # test output is escaped, never rendered as HTML
    assert "&lt;b&gt;exploded&lt;/b&gt;" in html
    assert "<details>" in html and "<pre><code>" in html
    assert "Skipped tests (1)" in html
    assert "Passed tests (1)" in html


def test_passing_tests_hidden_by_default():
    r = results.parse_pytest_xml(FIXTURES / "passing-results.xml")
    html = results.generate_summary(r, JobSummary()).stringify()
    assert "all 2 tests passed" in html
    assert "Passed tests" not in html
    assert "Failures" not in html


def test_long_lists_are_capped(tmp_path):
    cases = "".join(f'<testcase classname="c" name="t{i}" time="0"><failure>x</failure></testcase>' for i in range(results.MAX_LISTED_TEST_CASES + 5))
    xml = tmp_path / "r.xml"
    xml.write_text(f"<testsuite>{cases}</testsuite>")
    html = results.generate_summary(results.parse_pytest_xml(xml), JobSummary()).stringify()
    assert "and 5 more" in html


# ---------- coverage ----------

def test_coverage_parse():
    c = cov.parse_coverage_xml(FIXTURES / "mixed-coverage.xml")
    assert c["total_lines"] > 0
    assert 0 < c["coverage_percentage"] < 100
    assert c["packages"]


def test_coverage_summary_threshold_icons():
    c = cov.parse_coverage_xml(FIXTURES / "passing-coverage.xml")
    assert round(c["coverage_percentage"]) == 60
    below = cov.generate_summary(c, JobSummary(), threshold=70).stringify()
    above = cov.generate_summary(c, JobSummary(), threshold=50).stringify()
    assert "🔴 Coverage: 60.00% (minimum 70%)" in below
    assert "🟢 Coverage: 60.00% (minimum 50%)" in above
    assert "Coverage by file" in above


def test_coverage_package_without_classes(tmp_path):
    xml = tmp_path / "c.xml"
    xml.write_text('<coverage line-rate="1" lines-valid="0" lines-covered="0"><packages><package name="empty"/></packages></coverage>')
    c = cov.parse_coverage_xml(xml)
    cov.generate_summary(c, JobSummary())  # used to raise KeyError: 'files'


# ---------- main ----------

@pytest.fixture
def gh_env(tmp_path, monkeypatch):
    summary = tmp_path / "summary.md"
    output = tmp_path / "output.txt"
    summary.touch()
    output.touch()
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(summary))
    monkeypatch.setenv("GITHUB_OUTPUT", str(output))
    for key in list(os.environ):
        if key.startswith("INPUT_"):
            monkeypatch.delenv(key)

    def run(**inputs):
        for key, value in inputs.items():
            monkeypatch.setenv(f"INPUT_{key.upper()}", str(value))
        code = 0
        try:
            main.main()
        except SystemExit as e:
            code = e.code
        outputs = {}
        lines = iter(output.read_text().splitlines())
        for line in lines:  # name<<DELIMITER / value / DELIMITER, or name=value
            if "<<" in line:
                name, delimiter = line.split("<<", 1)
                value = []
                for part in lines:
                    if part == delimiter:
                        break
                    value.append(part)
                outputs[name] = "\n".join(value)
            elif "=" in line:
                name, value = line.split("=", 1)
                outputs[name] = value
        return code, summary.read_text(), outputs

    return run


def test_main_passing(gh_env):
    code, summary, out = gh_env(
        pytest_results_file=FIXTURES / "passing-results.xml",
        pytest_cov_file=FIXTURES / "passing-coverage.xml",
        pytest_cov_failure_threshold=50,
    )
    assert code == 0
    assert out["tests_passed"] == "true" and out["coverage_passed"] == "true" and out["error"] == "false"
    assert out["coverage_percentage"] == "60.00"
    assert "Pytest" in summary and "Coverage" in summary


def test_main_fails_on_low_coverage(gh_env):
    code, _, out = gh_env(
        pytest_results_file=FIXTURES / "passing-results.xml",
        pytest_cov_file=FIXTURES / "passing-coverage.xml",
        pytest_cov_failure_threshold=70,
    )
    assert code == 5
    assert out["coverage_passed"] == "false" and out["error"] == "true"


def test_main_fails_on_test_failures(gh_env):
    code, _, out = gh_env(pytest_results_file=FIXTURES / "mixed-results.xml", pytest_cov_file="NONE")
    assert code == 5
    assert out["tests_passed"] == "false" and out["skipped_tests"] == "1" and out["passed_tests"] == "1"


def test_main_respects_add_to_job_summary_inputs(gh_env):
    code, summary, _ = gh_env(
        pytest_results_file=FIXTURES / "passing-results.xml",
        pytest_cov_file=FIXTURES / "passing-coverage.xml",
        pytest_cov_failure_threshold=0,
        pytest_results_add_to_job_summary="false",
        pytest_cov_add_to_job_summary="false",
    )
    assert code == 0
    assert summary == ""


def test_main_missing_results_file(gh_env, tmp_path):
    code, _, out = gh_env(pytest_results_file=tmp_path / "nope.xml")
    assert code == 2
    assert out["error"] == "true"


def test_main_rejects_xml_entities_and_bad_xml(gh_env, tmp_path):
    bomb = tmp_path / "bomb.xml"
    bomb.write_text('<?xml version="1.0"?><!DOCTYPE t [<!ENTITY a "aaaa"><!ENTITY b "&a;&a;&a;">]><testsuite>&b;</testsuite>')
    code, _, out = gh_env(pytest_results_file=bomb)
    assert code == 2 and out["error"] == "true"

    broken = tmp_path / "broken.xml"
    broken.write_text("<testsuite><testcase")
    code, _, _ = gh_env(pytest_results_file=broken)
    assert code == 2
