# Local Pilot

Local Pilot is a Windows desktop app that puts an AI assistant in the Explorer right-click menu. Right-click a file or folder and choose "Ask Local Pilot" to open a window with that item's metadata and content loaded. You can ask questions about the item, or turn on Agent Mode to let the model inspect files and write results. Responses come from the Groq cloud API or from a local Ollama model.

<!-- Screenshot: add an image of the app window with a file loaded here. -->

## Features

- **Right-click menu**: registers "Ask Local Pilot" for files and folders in Windows Explorer.
- **Ask mode**: sends one prompt built from the selected file or folder and shows the streamed reply.
- **Agent Mode**: a ReAct loop (up to 15 iterations) with four tools:
  - `list_dir`: list a directory with types and sizes.
  - `tree_dir`: recursive directory tree, default depth 3.
  - `read_file`: read a text file (first 6000 characters).
  - `write_file`: create or overwrite a file.
- **Groq or local Ollama**: pick a local Ollama model, or a `groq:` model when a Groq API key is set in `.env`.
- **File types**: plain text and code, PDF (PyMuPDF), DOCX (python-docx), directories (tree view), and binary files (printable ASCII strings are extracted).
- **Tray icon**: a tray process with "Open Local Pilot" and "Quit".
- **Single instance**: the app listens on `127.0.0.1:65432`. Later launches send the new path to the running window.

## How it works

`main.py` reads the file path from the command line. If the app is not running, it starts the window and tray icon and listens for later requests on a local socket. If it is already running, it forwards the path and exits. The window loads file metadata and content, then either builds a single prompt for Ask mode or passes the request to the agent orchestrator, which calls the tools and feeds results back to the model.

```mermaid
flowchart LR
    Menu[Explorer context menu] --> Window[App window]
    Window --> Ask[Prompt builder]
    Window --> Agent[Agent orchestrator]
    Ask --> LLM[Groq or Ollama]
    Agent --> LLM
    Agent --> Tools[File tools]
```

## Setup

Both routes need Python 3.11+ and Windows. Run the commands from the repository folder.

**Route 1: setup.bat**

```bat
setup.bat
```

This creates `.venv`, installs `requirements.txt`, and registers the right-click menu with `scripts/register-context-menu.ps1`. It does not install Ollama. Rename `.env.example` to `.env` and set `GROQ_API_KEY` if you want Groq models.

**Route 2: scripts/setup.ps1**

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

This installs Python and uv if missing, runs `uv sync`, installs Ollama if missing, starts the Ollama server, detects the GPU, and pulls a model. It does not register the context menu. To add the menu, run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\register-context-menu.ps1
```

To remove the menu entry, run `scripts/unregister-context-menu.ps1`.

Get Ollama from https://ollama.com/download.

## Usage

- Right-click a file or folder in Explorer and choose "Ask Local Pilot".
- Or double-click `run.bat` to open the window without a file. `run.bat` requires that `setup.bat` has already created `.venv`.
- Choose a model from the dropdown and type a question. Press Enter or click Send.
- Turn on the "Agent Mode" switch to let the model use the tools. Agent Mode runs from the selected item's folder (or the current directory if no item is loaded). If the task asks to create or write a file, the orchestrator requires a `write_file` call before it accepts a final answer.
- Closing the window hides it. Use the tray icon to reopen or quit.
- The Groq models appear in the dropdown when `GROQ_API_KEY` is set in `.env`.

## Tests

Run the test suite with:

```bat
test.bat
```

Or directly:

```text
python -m pytest tests/
```

`test.bat` uses `.venv\Scripts\python`. The tests cover:

- `tests/agent/test_orchestrator.py`: Groq and local model parsing, path resolution, message truncation, multiline JSON Action Input parsing, and the write-file interception check.
- `tests/agent/test_tools.py`: `tree_dir`, `read_file`, and `write_file` (create and overwrite).
- `tests/test_ollama_service.py`: localhost base URL, connection check timeout behavior, and fast-path model selection.

`test_tray.py` is a manual tray icon script, not part of `tests/`.

## Project structure

```text
local-pilot/
├── main.py                  Entry point, single-instance socket, tray launch
├── tray.py                  System tray icon (pystray)
├── run.bat                  Launches main.py with pythonw
├── setup.bat                Creates .venv, installs requirements, registers menu
├── test.bat                 Runs pytest on tests/
├── requirements.txt         Pinned dependencies
├── pyproject.toml           Package metadata and dependencies
├── .env.example             Example Groq API key file
├── app/
│   ├── file_service.py      Metadata, PDF/DOCX/text/binary reading, dir tree
│   ├── prompt_builder.py    Ask mode prompt template
│   ├── groq_service.py      Groq streaming client
│   ├── ollama_service.py    Ollama client, model detection and pulling
│   ├── system_detector.py   GPU, RAM, CPU detection for model choice
│   ├── agent/
│   │   ├── orchestrator.py  ReAct loop and tool dispatch
│   │   ├── prompts.py       Agent system prompt
│   │   └── tools.py         list_dir, tree_dir, read_file, write_file
│   └── gui/                 CustomTkinter window and widgets
├── scripts/
│   ├── setup.ps1            Full bootstrap including Ollama and a model
│   ├── register-context-menu.ps1
│   ├── unregister-context-menu.ps1
│   └── install.reg          Static registry example
└── tests/                   pytest suite
```

## Limitations and privacy

- Windows only. The context menu uses the Windows registry, and GPU detection calls `nvidia-smi` and PowerShell WMI.
- In Groq mode, the selected file's contents and your prompt are sent to the Groq API. Local Ollama mode keeps inference on your machine.
- Agent Mode can create or overwrite files without asking for confirmation. Its paths are not restricted to the selected folder: absolute paths are used as given, and relative paths resolve against the starting folder.
- Generic file content is cut to 12 KB before it is placed in an Ask mode prompt. Agent `read_file` cuts at 6000 characters, and directory trees have their own limits.
- The context menu is registered under the current user. `scripts/unregister-context-menu.ps1` removes the menu entry.
- Session history is kept in memory only; closing the app clears it.
