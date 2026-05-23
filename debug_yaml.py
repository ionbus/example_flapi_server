#!/usr/bin/env python3
"""Debug script to understand the YAML parsing issue."""

from __future__ import annotations

import yaml

# Test both formats
multiline_yaml = """
index_body: |
  <h3>Welcome to the Example Flapi Server</h3>
  <p>This is a FastAPI server that demonstrates how to create simple web apps
  using the Flapi framework.</p>
"""

singleline_yaml = """
index_body: "<h3>Welcome to the Example Flapi Server</h3>"
"""

print("=" * 60)
print("MULTI-LINE YAML")
print("=" * 60)
multi = yaml.safe_load(multiline_yaml)
index_body_multi = multi.get("index_body")
print(f"Type: {type(index_body_multi)}")
print(f"Repr: {repr(index_body_multi)}")
print(f"Length: {len(index_body_multi)}")
print(f"First 50 chars: {repr(index_body_multi[:50])}")
print(f"Last 50 chars: {repr(index_body_multi[-50:])}")
print()

print("=" * 60)
print("SINGLE-LINE YAML")
print("=" * 60)
single = yaml.safe_load(singleline_yaml)
index_body_single = single.get("index_body")
print(f"Type: {type(index_body_single)}")
print(f"Repr: {repr(index_body_single)}")
print(f"Length: {len(index_body_single)}")
print()

print("=" * 60)
print("AFTER .strip()")
print("=" * 60)
stripped = index_body_multi.strip()
print(f"Type: {type(stripped)}")
print(f"Repr: {repr(stripped)}")
print(f"Length: {len(stripped)}")
print(f"Equal to single-line? {stripped == index_body_single}")
