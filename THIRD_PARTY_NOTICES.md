# Third-party notices

This project (`buddy-alexa`) is released under the MIT License (see [LICENSE](LICENSE)). It depends on the packages below. Their code is **not copied into this repository**. They are installed from PyPI into the project's virtual environment, and their own licenses apply to them.

## How each dependency is used

The level of use decides what obligations apply when the project is shared.

| Level | Meaning | Packages |
|---|---|---|
| **A. Imported** | `jarvis_alexa_bridge.py` imports the package directly | `fastapi`, `openjarvis` |
| **B. Launched** | Run as a separate process by a command line. The bridge doesn't import it. | `uvicorn` (`uvicorn jarvis_alexa_bridge:app`) |
| **C. Installed, not imported** | Installed for the SDK's cloud engine or its dependencies. The bridge file doesn't import it. | `google-genai`, `httpx` |
| **D. Runtime** | The interpreter the project runs on | Python 3.11, 3.12 or 3.13 |

Obligations by level:

- **Unmodified packages installed from PyPI** (all levels above): no copy of their code is shipped in this repository, so only the notice in their own package applies when you distribute the environment.
- **If you redistribute the environment** (a Docker image, a zipped `.venv`, or a sandbox snapshot that contains the packages): include each package's license text and copyright notice. MIT (`fastapi`) and BSD-3-Clause (`uvicorn`, `httpx`) require the notice to be kept. Apache-2.0 (`openjarvis`, `google-genai`) requires a copy of the license and any NOTICE file. None of the wheels checked contained a NOTICE file.
- **If you modify a package** and redistribute it: the license's modification notice rules apply, and Apache-2.0 requires marking changed files.

## Packages

| Package | Version checked | License | Level | License text in the package |
|---|---|---|---|---|
| `openjarvis` | 1.0.2 | Apache-2.0 | A | `openjarvis-1.0.2.dist-info/licenses/LICENSE` |
| `fastapi` | 0.168.0 | MIT | A | `fastapi-0.168.0.dist-info/licenses/LICENSE` |
| `uvicorn` | 0.56.0 | BSD-3-Clause | B | `uvicorn-0.56.0.dist-info/licenses/LICENSE.md` |
| `google-genai` | 3.9.0 | Apache-2.0 | C | `google_genai-3.9.0.dist-info/licenses/LICENSE` |
| `httpx` | 0.29.0 | BSD-3-Clause | C | `httpx-0.29.0.dist-info/licenses/LICENSE.md` |
| Python | 3.11–3.13 | PSF License | D | Shipped with the interpreter |

Versions are the ones checked when this file was written. Run the full scan below to see transitive dependencies too.

## Full scan

```bash
source .venv/bin/activate
python -m pip install pip-licenses
pip-licenses --from=mixed --format=markdown
```

Review any license that is not MIT, BSD, Apache-2.0 or PSF before sharing the project.

## Services

Services used at run time (Amazon Alexa, Google Gemini, InstaBox, Cloudflare) are governed by their own terms, not by these licenses. See [08 — Licenses and compliance](docs/08-licenses-and-compliance.md#3-third-party-services-and-their-terms).
