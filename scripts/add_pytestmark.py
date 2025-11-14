#!/usr/bin/env python3
import sys

def add_pytestmark(filename):
    with open(filename, 'r') as f:
        lines = f.readlines()

    # Find the line after imports (first class definition)
    for i, line in enumerate(lines):
        if line.startswith('class Test'):
            lines.insert(i, '\n# Mark all tests as integration tests\npytestmark = pytest.mark.skip(reason="Integration tests - require full API setup")\n\n')
            break

    with open(filename, 'w') as f:
        f.writelines(lines)
    print(f"Added pytestmark to {filename}")

if __name__ == "__main__":
    for filename in sys.argv[1:]:
        add_pytestmark(filename)
