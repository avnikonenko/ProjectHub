# Install and run

## Install a wheel

For most users, start with the [v0.2.8 wheel](https://github.com/avnikonenko/ProjectHub/releases/download/v0.2.8/projecthub_local-0.2.8-py3-none-any.whl).
It includes the interface and migrations and runs on Linux with Python 3.11+.
Open a terminal in the download directory. Pick pipx or Conda and use the
filename you downloaded.

### With pipx

[Install pipx](https://pipx.pypa.io/latest/how-to/install-pipx.html) if needed.

```bash
pipx install ./projecthub_local-0.2.8-py3-none-any.whl
projecthub
```

If the launcher is outside your `PATH`, run `pipx ensurepath` and reopen the
terminal.

### With Conda

Use this option if you already use Conda.

```bash
conda create -n projecthub -c conda-forge python=3.12 pip
conda activate projecthub
python -m pip install ./projecthub_local-0.2.8-py3-none-any.whl
projecthub
```

Install Git for repository inspection. Contributors can also
[build a wheel](DEVELOPER_HOME.md#build-a-wheel).

## Install from source

On Linux, install Python 3.11+ with `venv`, Git, and Node.js 22.18+ with npm.
Run these commands from your [ProjectHub checkout](https://github.com/avnikonenko/ProjectHub).

```bash
bash scripts/install.sh
projecthub
```

Keep the checkout. If `projecthub` is outside your `PATH`, run `bash scripts/projecthub`.

## Connect a terminal assistant (optional)

The v0.2.8 wheel predates `connect`. Use the [source installation](#install-from-source)
or a newer wheel that includes the command.

With Codex or Claude Code already installed, run one setup command in a regular
terminal on the ProjectHub machine:

```bash
projecthub connect --agent codex
# Or, for Claude Code:
projecthub connect --agent claude
```

This registers the local ProjectHub MCP server and installs the
`projecthub-notes` skill for the chosen assistant. Run it once in each
assistant profile you want to connect. From a source checkout, use
`bash scripts/projecthub connect --agent codex` if `projecthub` is outside your
`PATH`.

Start ProjectHub, open a fresh session in the same assistant profile, and ask
it to list your ProjectHub projects. Local MCP access needs no manual sandbox
changes or shell proxy setup. [Terminal-agent setup and troubleshooting](TERMINAL_AGENTS.md#connect-projecthub-to-your-assistant)

## Upgrade ProjectHub

Stop ProjectHub and install the new version using the same method. For a wheel
upgrade, use the filename you downloaded. If you want a backup before upgrading,
[copy your data directory](#configuration-and-backups) while ProjectHub is stopped.

| Installation | Update command |
| --- | --- |
| pipx | `pipx install --force ./projecthub_local-0.2.8-py3-none-any.whl` |
| Conda | Run `conda activate projecthub`, then `python -m pip install --upgrade ./projecthub_local-0.2.8-py3-none-any.whl`. |
| Git checkout | In the checkout, run `git pull --ff-only`, then `bash scripts/install.sh`. |

Start ProjectHub again. Database migrations run automatically.

## Start a project

For AI generation, install and sign in to the CLI you want to use. Run
`codex login` for Codex or `claude auth login` for Claude Code. You can browse
saved projects and manage notes with ProjectHub alone. [AI setup guide](AI_GENERATION.md#ai-provider)

1. Open [ProjectHub](http://127.0.0.1:8766) and click **Add project**. You can link a local Git repository.
2. In **Sources**, link a Codex or Claude Code session, or use **Import conversation**.
3. Choose **Codex** or **Claude Code** in the project’s **AI settings**. In **Generate**, select **Overview** and **Knowledge**, then click **Regenerate selected**. [Generation guide](AI_GENERATION.md)
4. Open **Overview** and **Knowledge → Knowledge Summary & records** to read your saved results. Follow citations to check the original evidence.

To diagram one workflow, open **Scheme → Focused Scheme** and ask, for example,
“How do imported conversations become searchable?” Then click **Generate focused
scheme**. [Focused Scheme guide](SCHEME.md#focused-scheme)

Press Ctrl+C in the terminal to stop ProjectHub.

## Link a local session

Open **Sources → Link session**, choose Codex or Claude Code, and enter the
session ID. Preview the match before linking it. Select a profile if the
session belongs to a different local profile.

| Linked session | How to pick up new messages |
| --- | --- |
| **Codex** | History sync checks linked sessions automatically by default. To refresh manually, use **History → Source details → Refresh Codex index**. |
| **Claude Code** | In **Sources → Project sessions**, choose **Refresh session**, preview the changes, and save the update. Earlier source copies remain available. |

Read the updated transcript in **History**. Use **Generate** to refresh saved
results with the new messages. [History sync settings](AI_GENERATION.md#history-sync)

## Import conversations

In **Sources → Import conversation**, choose a public share link or a UTF-8 file. Use the preview to check speaker roles, message counts, and source availability. After saving, manage the conversation in **Sources** or read the transcript in **History**. If a Claude link returns HTTP 403, download or export the conversation on Claude and use **Import from file**.

JSON files can contain one conversation with messages in their original order. Use `role` and `content` for each message. Include `id` and `timestamp` when the export provides them.

```json
{
  "title": "Import design discussion",
  "messages": [
    {"role": "user", "content": "Why validate before saving?"},
    {"role": "assistant", "content": "So malformed imports leave the project untouched."}
  ]
}
```

For Markdown, put each speaker heading on its own line. Keep headings that are part of code inside fenced code blocks.

```markdown
# Import design discussion

## User
Why validate before saving?

## Assistant
So malformed imports leave the project untouched.
```

ProjectHub also accepts a single Claude JSON conversation with `chat_messages`. For a multi-conversation account export, extract the object for the conversation you want and save it as its own JSON file. If the export includes a conversation UUID, ProjectHub can recognize a later export of the same conversation and ask you to confirm the update. One-sided conversations require confirmation as partial. Use **Source copies** in the saved transcript to download the original file or a copy of an earlier import. The project JSON export also includes these copies.

## Export a project

Open **Export project** in the project header and choose a format.

- **ZIP archive.** Extract it and open `index.md` to browse your saved results.
  It also includes Mermaid diagrams, structured records and revisions in
  `project.json`, and available copies of original sources.
- **JSON file.** Download the structured project records as a standalone file.
  This option is also available in Notes.

Export uses saved data and runs without AI. Both formats can contain original
conversation text and source files, so review the contents before sharing.
For a backup you can restore as a workspace, copy the application data directory.

## Configuration and backups

- **Settings.** Run `projecthub config` for the file path. The default is `~/.config/projecthub/config.toml`. Environment variables take precedence at startup. Restart after file edits. [Example configuration](https://github.com/avnikonenko/ProjectHub/blob/main/config.example.toml)
- **Backups.** Stop ProjectHub before copying its data directory. Source and wheel installations default to `~/.local/share/projecthub`. Copy the whole directory to preserve saved results, conversations, notes, TODOs, and local files. Copy your configuration file separately to keep those settings too.
