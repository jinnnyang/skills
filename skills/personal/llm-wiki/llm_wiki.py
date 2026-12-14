"""Compatibility shim.

The single implementation of the LLM Wiki client lives in the
llm-wiki-admin skill.  Importing ``llm_wiki`` from here returns that
module, and running this file forwards to its CLI.
"""

import importlib.util as _importlib_util
import sys as _sys
from pathlib import Path as _Path

_CORE = _Path(__file__).resolve().parent.parent / "llm-wiki-admin" / "scripts" / "llm_wiki.py"
if not _CORE.is_file():
    raise ImportError(f"llm-wiki-admin client not found: {_CORE}")

_spec = _importlib_util.spec_from_file_location("_llm_wiki_core", _CORE)
_module = _importlib_util.module_from_spec(_spec)
_spec.loader.exec_module(_module)

if __name__ == "__main__":
    raise SystemExit(_module.main())
else:
    _sys.modules[__name__] = _module
