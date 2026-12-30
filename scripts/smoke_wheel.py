# SPDX-License-Identifier: Apache-2.0
"""Exercise the built wheel with the README quickstart outside the checkout."""

import json
import os
import shutil
import subprocess
import tempfile
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    (wheel,) = (ROOT / "dist").glob("rx_arrow-*.whl")
    with tempfile.TemporaryDirectory() as tmp:
        work = Path(tmp).resolve()
        if work.is_relative_to(ROOT):
            raise RuntimeError("Set the temporary directory outside the checkout")

        env = work / "venv"
        venv.create(env, with_pip=True)
        windows = os.name == "nt"
        scripts = env / ("Scripts" if windows else "bin")
        python = scripts / ("python.exe" if windows else "python")
        cli = scripts / ("rx-arrow.exe" if windows else "rx-arrow")
        child_env = dict(os.environ, PYTHONPATH="", PYTHONUTF8="1", NO_COLOR="1")

        def run(*args: str | Path, capture: bool = False) -> str:
            result = subprocess.run(
                args,
                cwd=work,
                env=child_env,
                check=True,
                stdout=subprocess.PIPE if capture else None,
                encoding="utf-8",
            )
            return result.stdout or ""

        run(python, "-I", "-m", "pip", "install", wheel)
        origin = run(
            python, "-I", "-c", "import rx_arrow; print(rx_arrow.__file__)", capture=True
        ).strip()
        if not Path(origin).resolve().is_relative_to(env):
            raise RuntimeError(f"Unexpected rx_arrow import location: {origin}")

        run(cli, "--help")
        sample = work / "data" / "sample"
        sample.mkdir(parents=True)
        for source in (ROOT / "data" / "sample").glob("*.RRF"):
            shutil.copy2(source, sample)
        run(
            cli,
            "build",
            "--rxnorm-dir",
            "data/sample",
            "--rxnorm-release",
            "synthetic-demo",
            "--out",
            "rx_bundle",
        )
        concept = json.loads(run(cli, "lookup", "200", "--bundle", "rx_bundle", capture=True))
        if concept.get("rxcui") != "200":
            raise RuntimeError(f"Unexpected synthetic lookup result: {concept}")
        print(f"{wheel.name} passed the synthetic quickstart (RxCUI 200)")


if __name__ == "__main__":
    main()
