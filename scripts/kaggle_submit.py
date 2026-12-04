#!/usr/bin/env python3
"""
Submit `submission.zip` to the Kaggle competition:
  google-verifiable-quantum-circuit-compilation
"""

import json
import os
import pathlib
import subprocess
import sys

COMP_SLUG = "google-verifiable-quantum-circuit-compilation"


def configure_auth():
    token = os.environ.get("KAGGLE_API_TOKEN") or os.environ.get("KAGGLE_TOKEN")
    user = os.environ.get("KAGGLE_USERNAME")
    key = os.environ.get("KAGGLE_KEY")

    kaggle_dir = pathlib.Path.home() / ".kaggle"
    kaggle_dir.mkdir(parents=True, exist_ok=True)

    if token:
        (kaggle_dir / "access_token").write_text(token.strip())
        os.chmod(kaggle_dir / "access_token", 0o600)
        os.environ["KAGGLE_API_TOKEN"] = token.strip()
        return True
    if user and key:
        (kaggle_dir / "kaggle.json").write_text(
            json.dumps({"username": user.strip(), "key": key.strip()})
        )
        os.chmod(kaggle_dir / "kaggle.json", 0o600)
        return True
    return False


def main():
    sub_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "submission.zip")
    msg = sys.argv[2] if len(sys.argv) > 2 else "Automated VQCC submission"
    if not sub_path.exists():
        print(f"ERROR: {sub_path} does not exist.", file=sys.stderr)
        sys.exit(1)
    if not configure_auth():
        print("ERROR: Missing Kaggle credentials in environment.", file=sys.stderr)
        sys.exit(2)

    cmd = ["kaggle", "competitions", "submit", "-c", COMP_SLUG, "-f", str(sub_path), "-m", msg]
    print("+", " ".join(cmd))
    subprocess.run(cmd, check=True)
    subprocess.run(["kaggle", "competitions", "submissions", "-c", COMP_SLUG], check=False)


if __name__ == "__main__":
    main()
