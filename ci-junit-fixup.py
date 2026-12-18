#!/usr/bin/env python3
"""Make resulttool's junit.xml usable as a GitLab JUnit report.

Usage: ci-junit-fixup.py JUNIT_XML [MACHINE]

resulttool junit has two problems for GitLab:

- It copies the ptest logs into the XML unescaped. The ANSI color codes
  (Boost.UT) and other control characters in them are not allowed in
  XML 1.0, so GitLab cannot parse the report. Strip them.

- Every image runs the same image tests (ping, ssh, ptest-runner), under
  the same classname and name. GitLab keeps one result per
  classname/name, so all but one image's results disappear. Put the image
  name into the classname, for example gnuradio4-ptest-image/testimage.

The file is rewritten in place.
"""

import re
import sys
import xml.etree.ElementTree as ET

# ANSI CSI sequences first, then any other character XML 1.0 forbids
# (everything below 0x20 except tab, newline and carriage return).
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
CONTROL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def image_name(run_name, machine):
    """runtime_<image>_<machine>_<timestamp> -> <image>.

    MACHINE comes from the caller because names such as qemux86_64 contain
    underscores. Fall back to the whole run name if it does not match.
    """
    if machine:
        m = re.fullmatch(r"runtime_(.+)_%s_\d+" % re.escape(machine), run_name)
        if m:
            return m.group(1)
    return run_name


def main():
    path = sys.argv[1]
    machine = sys.argv[2] if len(sys.argv) > 2 else ""

    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    text = CONTROL.sub("", ANSI.sub("", text))

    root = ET.fromstring(text)
    # resulttool's layout: <testsuites> holds one <testsuite> per test run,
    # which holds the "Image Tests" and "Package Tests" suites.
    for run in root.findall("testsuite"):
        image = image_name(run.get("name", ""), machine)
        for case in run.iter("testcase"):
            case.set("classname", "%s/%s" % (image, case.get("classname", "")))

    ET.ElementTree(root).write(path, encoding="UTF-8", xml_declaration=True)


if __name__ == "__main__":
    main()
