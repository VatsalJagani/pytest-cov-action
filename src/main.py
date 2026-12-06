import os
import sys

sys.path.append(os.path.dirname(__file__))

from xml.etree.ElementTree import ParseError

import github_action_toolkit as gat
from defusedxml import DefusedXmlException
from github_action_toolkit import JobSummary
import pytest_results_handler
import pytest_cov_report_handler


def _write(summary: JobSummary, what: str):
    try:
        summary.write()
    except ValueError as e:
        # The summary is over GitHub's 1 MiB limit (or no summary file is set):
        # keep the run going and say why the section is missing.
        gat.warning(f"Could not add the {what} to the job summary: {e}")


def _parse(parser, path, what):
    try:
        return parser(path)
    except (ParseError, DefusedXmlException) as e:
        gat.error(f"Could not read the {what} '{path}': {e}")
        gat.set_output('error', 'true')
        sys.exit(2)


def main():
    gat.print_all_user_inputs()

    pytest_results_file = gat.get_user_input('pytest_results_file')

    pytest_cov_file = gat.get_user_input('pytest_cov_file')
    pytest_cov_file = None if not pytest_cov_file or pytest_cov_file == "NONE" else pytest_cov_file

    pytest_results_add_to_job_summary = gat.get_user_input_as('pytest_results_add_to_job_summary', bool, True)
    pytest_cov_add_to_job_summary = gat.get_user_input_as('pytest_cov_add_to_job_summary', bool, True)
    pytest_cov_failure_threshold = gat.get_user_input_as('pytest_cov_failure_threshold', float, 0.0)
    show_passing_test_cases = gat.get_user_input_as('show_passing_test_cases', bool, False)

    # Pytest Results
    if not pytest_results_file or not os.path.isfile(pytest_results_file):
        gat.error(f"Pytest results file not found: '{pytest_results_file}'. Run pytest with --junitxml=<file> first.")
        gat.set_output('error', 'true')
        sys.exit(2)

    pytest_result = _parse(pytest_results_handler.parse_pytest_xml, pytest_results_file, "pytest results file")
    is_pytest_passed = pytest_results_handler.is_passed(pytest_result)
    print(f"is_pytest_passed = {is_pytest_passed}")

    for name in ('total_tests', 'passed_tests', 'failed_tests', 'skipped_tests', 'errors'):
        gat.set_output(name, pytest_result[name])
    gat.set_output('tests_passed', str(is_pytest_passed).lower())

    if pytest_results_add_to_job_summary:
        pytest_summary = JobSummary()
        pytest_results_handler.generate_summary(pytest_result, pytest_summary, show_passing_test_cases)
        _write(pytest_summary, "pytest results")

    if not is_pytest_passed:
        gat.error(f"{pytest_result['failed_tests'] + pytest_result['errors']} of {pytest_result['total_tests']} tests failed.")

    # Pytest Coverage Report
    is_coverage_passed = True
    if pytest_cov_file:
        if not os.path.isfile(pytest_cov_file):
            gat.error(f"Coverage file not found: '{pytest_cov_file}'. Run pytest with --cov-report=xml:<file> first.")
            gat.set_output('error', 'true')
            sys.exit(2)

        pytest_cov_result = _parse(pytest_cov_report_handler.parse_coverage_xml, pytest_cov_file, "coverage file")
        pytest_cov = pytest_cov_result["coverage_percentage"]
        print(f"pytest_overall_cov = {pytest_cov} %")
        gat.set_output('coverage_percentage', f"{pytest_cov:.2f}")

        is_coverage_passed = pytest_cov >= pytest_cov_failure_threshold
        if pytest_cov_add_to_job_summary:
            pytest_cov_summary = JobSummary()
            pytest_cov_report_handler.generate_summary(pytest_cov_result, pytest_cov_summary, pytest_cov_failure_threshold)
            _write(pytest_cov_summary, "coverage report")

        if not is_coverage_passed:
            gat.error(f"Coverage {pytest_cov:.2f}% is below the minimum of {pytest_cov_failure_threshold:g}%.")
    else:
        gat.warning("No pytest coverage report given.")

    gat.set_output('coverage_passed', str(is_coverage_passed).lower())
    gat.set_output('error', str(not (is_pytest_passed and is_coverage_passed)).lower())

    if not is_pytest_passed or not is_coverage_passed:
        sys.exit(5)


if __name__ == "__main__":
    main()
