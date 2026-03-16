# utils/check_yaml_secrets.py
#!/usr/bin/env python
import yaml
import sys
import re
import os


def check_file_for_secrets(file_path):
    """
    Check a YAML file for potential secrets
    Returns True if file passes checks, False if it contains secrets
    """
    # Skip checking secrets.local.yaml files
    if os.path.basename(file_path) == "secrets.local.yaml":
        return True

    # Read the file
    with open(file_path, "r") as f:
        try:
            content = f.read()
            data = yaml.safe_load(content)
        except yaml.YAMLError:
            print(f"Error parsing YAML file: {file_path}")
            return False

    # Check for high entropy strings that might be secrets
    secret_patterns = [
        # API Keys usually have specific patterns
        re.compile(r'key[-_]?["\']?\s*[:=]\s*["\']?[A-Za-z0-9]{16,}["\']?'),
        # AWS-style keys
        re.compile(r"(AKIA[0-9A-Z]{16})"),
        # Base64 encoded data
        re.compile(r'["\']?[A-Za-z0-9+/]{40,}[=]{0,2}["\']?'),
        # JWT tokens
        re.compile(r"eyJ[A-Za-z0-9-_]{10,}\.[A-Za-z0-9-_]{10,}\.[A-Za-z0-9-_]{10,}"),
        # Generic passwords
        re.compile(
            r'pass(word)?[-_]?["\']?\s*[:=]\s*["\']?[^"\'\s]{8,}["\']?', re.IGNORECASE
        ),
        # Check for __REF__ syntax but only in secrets.local.yaml files (which we already excluded)
        re.compile(r"__REF__\("),
    ]

    # Check content against patterns
    for pattern in secret_patterns:
        matches = pattern.findall(content)
        if matches:
            print(f"Potential secret found in {file_path}:")
            for match in matches:
                print(f"  - {match}")

            # Check if this is an allowed pattern in this file
            if "config.yaml" in file_path and "__REF__(" in content:
                # __REF__ syntax is allowed in config files
                continue
            else:
                return False

    # Check for secrets in structured data
    def check_dict_for_secrets(data, path=""):
        if not isinstance(data, dict):
            return True

        for key, value in data.items():
            current_path = f"{path}.{key}" if path else key

            # Check keys that might contain secrets
            secret_keys = [
                "password",
                "secret",
                "key",
                "token",
                "auth",
                "credential",
                "pw",
            ]
            if any(sk in key.lower() for sk in secret_keys):
                # If this is a direct secret value
                if isinstance(value, str) and not value.startswith("__REF__"):
                    # Check if it looks like a placeholder
                    if value.lower() not in [
                        "",
                        "placeholder",
                        "changeme",
                        "your_password_here",
                    ]:
                        print(
                            f"Potential secret found in {file_path} at path {current_path}"
                        )
                        return False

            # Recursively check nested structures
            if isinstance(value, dict):
                if not check_dict_for_secrets(value, current_path):
                    return False
            elif isinstance(value, list):
                for i, item in enumerate(value):
                    if isinstance(item, dict):
                        if not check_dict_for_secrets(item, f"{current_path}[{i}]"):
                            return False

        return True

    return check_dict_for_secrets(data)


def main():
    """Check all files provided as arguments for secrets"""
    exit_code = 0

    for file_path in sys.argv[1:]:
        if not check_file_for_secrets(file_path):
            exit_code = 1
            print(f"❌ Secrets detected in {file_path}")
        else:
            print(f"✅ No secrets detected in {file_path}")

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
