@echo off
setlocal
rem Windows launcher for llm-wiki-admin.
rem Set LLM_WIKI_PYTHON to a Python 3.9+ executable if auto-detection fails.
if defined LLM_WIKI_PYTHON (
  set "PY=%LLM_WIKI_PYTHON%"
  goto run
)
set "PY=%~dp0..\..\..\kernel-venv\Scripts\python.exe"
if exist "%PY%" goto run
set "PY=python"
:run
"%PY%" "%~dp0llm_wiki_admin.py" %*
