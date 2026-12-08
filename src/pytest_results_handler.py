import html
from defusedxml import ElementTree as ET

from github_action_toolkit import JobSummary

# GitHub rejects a step summary over 1 MiB, so long output is cut down.
MAX_TRACEBACK_CHARS = 4000
MAX_LISTED_TEST_CASES = 300


def _test_name(testcase):
    classname = testcase.get('classname') or ''
    name = testcase.get('name') or '<unnamed>'
    return f"{classname}.{name}" if classname else name


def _duration(testcase):
    try:
        return float(testcase.get('time') or 0)
    except ValueError:
        return 0.0


def _text(element):
    return (element.text or '').strip()


def _first_line(text, limit=150):
    line = (text or '').strip().splitlines()[0] if (text or '').strip() else ''
    return line if len(line) <= limit else line[:limit - 1] + '…'


def parse_pytest_xml(xml_file_path):
    tree = ET.parse(xml_file_path)
    root = tree.getroot()

    result = {
        'total_tests': 0,
        'passed_tests': 0,
        'failed_tests': 0,
        'skipped_tests': 0,
        'errors': 0,
        'total_time': 0.0,
        'test_cases': []
    }

    for testcase in root.iter('testcase'):
        result['total_tests'] += 1
        test_case = {
            'name': _test_name(testcase),
            'result': 'passed',
            'duration': _duration(testcase),
            'message': '',
            'details': '',
        }
        result['total_time'] += test_case['duration']

        failure = testcase.find('failure')
        error = testcase.find('error')
        skipped = testcase.find('skipped')
        if failure is not None:
            result['failed_tests'] += 1
            test_case['result'] = 'failed'
            test_case['message'] = failure.get('message') or ''
            test_case['details'] = _text(failure)
        elif error is not None:
            result['errors'] += 1
            test_case['result'] = 'error'
            test_case['message'] = error.get('message') or ''
            test_case['details'] = _text(error)
        elif skipped is not None:
            result['skipped_tests'] += 1
            test_case['result'] = 'skipped'
            test_case['message'] = skipped.get('message') or _text(skipped)
        else:
            result['passed_tests'] += 1

        result['test_cases'].append(test_case)

    return result


def is_passed(pytest_result):
    return pytest_result['failed_tests'] == 0 and pytest_result['errors'] == 0


def _cases(pytest_result, *results):
    return [tc for tc in pytest_result['test_cases'] if tc['result'] in results]


def _truncate(text, limit):
    return text if len(text) <= limit else text[:limit] + '\n… (truncated)'


def _details_block(label, inner_html):
    return f"<details>\n<summary>{html.escape(label, quote=False)}</summary>\n\n{inner_html}\n</details>\n"


def _pre(text):
    return f"<pre><code>{html.escape(text, quote=False)}</code></pre>"


def _table_html(rows):
    summary = JobSummary()
    summary.add_table(rows)
    return summary.stringify()


def _limited(cases):
    shown = cases[:MAX_LISTED_TEST_CASES]
    hidden = len(cases) - len(shown)
    return shown, hidden


def generate_summary(pytest_result, summary: JobSummary, show_passing_test_cases=False):
    total = pytest_result['total_tests']
    failed = pytest_result['failed_tests']
    errors = pytest_result['errors']

    if total == 0:
        summary.add_heading("⚠️ Pytest: no tests found", 2)
    elif is_passed(pytest_result):
        summary.add_heading(f"✅ Pytest: all {pytest_result['passed_tests']} tests passed", 2)
    else:
        summary.add_heading(f"❌ Pytest: {failed + errors} of {total} tests failed", 2)

    summary.add_table([
        ["Total", "✅ Passed", "❌ Failed", "💥 Errors", "⏭️ Skipped", "⏱️ Time"],
        [
            str(total),
            str(pytest_result['passed_tests']),
            str(failed),
            str(errors),
            str(pytest_result['skipped_tests']),
            f"{pytest_result['total_time']:.2f}s",
        ],
    ])

    broken, hidden = _limited(_cases(pytest_result, 'failed', 'error'))
    if broken:
        summary.add_heading("Failures", 3)
        summary.add_table([
            ["Test", "Result", "Time", "Message"],
            *[
                [tc['name'], tc['result'].capitalize(), f"{tc['duration']:.2f}s", _first_line(tc['message'] or tc['details'])]
                for tc in broken
            ],
        ])
        for tc in broken:
            if tc['details']:
                summary.add_raw(_details_block(f"🔎 {tc['name']}", _pre(_truncate(tc['details'], MAX_TRACEBACK_CHARS))))
        if hidden:
            summary.add_raw(f"<p>…and {hidden} more. See the pytest results file for the full list.</p>\n")

    skipped, hidden = _limited(_cases(pytest_result, 'skipped'))
    if skipped:
        rows = [["Test", "Reason"], *[[tc['name'], _first_line(tc['message'])] for tc in skipped]]
        more = f"<p>…and {hidden} more.</p>" if hidden else ""
        summary.add_raw(_details_block(f"⏭️ Skipped tests ({pytest_result['skipped_tests']})", _table_html(rows) + more))

    if show_passing_test_cases:
        passed, hidden = _limited(_cases(pytest_result, 'passed'))
        if passed:
            rows = [["Test", "Time"], *[[tc['name'], f"{tc['duration']:.2f}s"] for tc in passed]]
            more = f"<p>…and {hidden} more.</p>" if hidden else ""
            summary.add_raw(_details_block(f"✅ Passed tests ({pytest_result['passed_tests']})", _table_html(rows) + more))

    return summary
