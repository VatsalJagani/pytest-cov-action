from defusedxml import ElementTree as ET

from github_action_toolkit import JobSummary

def parse_coverage_xml(xml_file_path):
    tree = ET.parse(xml_file_path)
    root = tree.getroot()

    summary = {
        'total_lines': 0,
        'covered_lines': 0,
        'coverage_percentage': 0,
        'packages': {}
    }

    total_lines = root.get('lines-valid')
    if total_lines is not None:
        summary['total_lines'] = int(total_lines)

    covered_lines = root.get('lines-covered')
    if covered_lines is not None:
        summary['covered_lines'] = int(covered_lines)

    coverage_percentage = root.get('line-rate')
    if coverage_percentage is not None:
        summary['coverage_percentage'] = float(coverage_percentage) * 100

    for package in root.iter('package'):
        package_name = package.get('name', '')

        if package_name not in summary['packages']:
            summary['packages'][package_name] = {
                "total_lines": 0,
                "covered_lines": 0
            }
        package_dict = summary['packages'][package_name]

        for source_file in package.iter('class'):
            if 'files' not in package_dict:
                package_dict['files'] = {}

            file_name = source_file.get('filename') or source_file.get('name', '')
            if file_name not in package_dict['files']:
                package_dict['files'][file_name] = {
                    "total_lines": 0,
                    "covered_lines": 0
                }
            file_dict = package_dict['files'][file_name]

            for line in source_file.iter('line'):
                hits = int(line.attrib.get('hits', 0))

                file_dict['total_lines'] += 1
                package_dict['total_lines'] += 1

                if hits > 0:
                    file_dict['covered_lines'] += 1
                    package_dict['covered_lines'] += 1


    for package in summary['packages']:
        pkg = summary['packages'][package]
        pkg['coverage_percentage'] = \
            float(pkg['covered_lines'] / pkg['total_lines']) * 100 if pkg['total_lines'] > 0 else 100.0

        for source_file in pkg.get('files', {}):
            file_dict = pkg['files'][source_file]
            file_dict['coverage_percentage'] = \
                float(file_dict['covered_lines'] / file_dict['total_lines']) * 100 if file_dict['total_lines'] > 0 else 100.0

    return summary


def _status_icon(percentage, threshold):
    return "🟢" if percentage >= threshold else "🔴"


def generate_summary(coverage_data, summary: JobSummary, threshold=0.0):
    percentage = coverage_data['coverage_percentage']
    icon = _status_icon(percentage, threshold)
    heading = f"{icon} Coverage: {percentage:.2f}%"
    if threshold > 0:
        heading += f" (minimum {threshold:g}%)"
    summary.add_heading(heading, 2)

    summary.add_table([
        ["Lines", "Covered", "Missed"],
        [
            str(coverage_data['total_lines']),
            str(coverage_data['covered_lines']),
            str(coverage_data['total_lines'] - coverage_data['covered_lines']),
        ],
    ])

    # Per-file detail is long, so it starts collapsed.
    table_data = [["Package / File", "Lines", "Covered", "Coverage"]]
    for package_name, package in coverage_data['packages'].items():
        table_data.append([
            {"data": package_name or ".", "header": True},
            {"data": str(package['total_lines']), "header": True},
            {"data": str(package['covered_lines']), "header": True},
            {"data": f"{_status_icon(package['coverage_percentage'], threshold)} {package['coverage_percentage']:.2f}%", "header": True},
        ])
        for file_name, file_dict in package.get('files', {}).items():
            table_data.append([
                file_name,
                str(file_dict['total_lines']),
                str(file_dict['covered_lines']),
                f"{_status_icon(file_dict['coverage_percentage'], threshold)} {file_dict['coverage_percentage']:.2f}%",
            ])

    if len(table_data) > 1:
        table = JobSummary()
        table.add_table(table_data)
        summary.add_raw(
            "<details>\n<summary>📂 Coverage by file</summary>\n\n" + table.stringify() + "\n</details>\n"
        )
    return summary
