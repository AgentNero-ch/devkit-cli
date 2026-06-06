"""Tests for format converter."""

import json
import yaml
import tempfile
import os

import pytest
from devkit.converter import detect_format, read_file, write_file


def test_detect_format():
    """Test format detection from file extension."""
    assert detect_format("config.json") == "json"
    assert detect_format("data.yaml") == "yaml"
    assert detect_format("data.yml") == "yaml"
    assert detect_format("settings.toml") == "toml"
    assert detect_format("data.csv") == "csv"
    assert detect_format("unknown.xyz") is None


def test_json_roundtrip():
    """Test JSON read and write."""
    data = {"name": "test", "value": 42, "items": [1, 2, 3]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        temp_path = f.name

    try:
        # Read
        read_data, fmt = read_file(temp_path)
        assert fmt == "json"
        assert read_data == data

        # Write to new file
        output_path = temp_path + ".out"
        assert write_file(data, output_path, "json")

        # Verify
        with open(output_path, 'r') as f:
            assert json.load(f) == data
    finally:
        os.unlink(temp_path)
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_yaml_roundtrip():
    """Test YAML read and write."""
    data = {"name": "test", "value": 42, "items": [1, 2, 3]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(data, f)
        temp_path = f.name

    try:
        # Read
        read_data, fmt = read_file(temp_path)
        assert fmt == "yaml"
        assert read_data == data

        # Write to new file
        output_path = temp_path + ".out"
        assert write_file(data, output_path, "yaml")

        # Verify
        with open(output_path, 'r') as f:
            assert yaml.safe_load(f) == data
    finally:
        os.unlink(temp_path)
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_json_to_yaml_conversion():
    """Test converting JSON to YAML."""
    data = {"name": "test", "value": 42}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        input_path = f.name

    output_path = input_path + ".yaml"

    try:
        # Read JSON
        read_data, _ = read_file(input_path)
        assert read_data == data

        # Write as YAML
        assert write_file(read_data, output_path, "yaml")

        # Verify YAML output
        with open(output_path, 'r') as f:
            yaml_data = yaml.safe_load(f)
            assert yaml_data == data
    finally:
        os.unlink(input_path)
        if os.path.exists(output_path):
            os.unlink(output_path)


def test_csv_roundtrip():
    """Test CSV read and write."""
    data = [
        {"name": "Alice", "age": "30", "city": "NYC"},
        {"name": "Bob", "age": "25", "city": "LA"},
    ]

    with tempfile.NamedTemporaryFile(mode='w', suffix='.csv', delete=False) as f:
        import csv
        writer = csv.DictWriter(f, fieldnames=["name", "age", "city"])
        writer.writeheader()
        writer.writerows(data)
        temp_path = f.name

    try:
        # Read
        read_data, fmt = read_file(temp_path)
        assert fmt == "csv"
        assert len(read_data) == 2
        assert read_data[0]["name"] == "Alice"

        # Write to new file
        output_path = temp_path + ".out"
        assert write_file(read_data, output_path, "csv")

        # Verify
        with open(output_path, 'r') as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            assert len(rows) == 2
            assert rows[1]["name"] == "Bob"
    finally:
        os.unlink(temp_path)
        if os.path.exists(output_path):
            os.unlink(output_path)
