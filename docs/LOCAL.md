# Building on your own computer

The user decided on 24 December to build in the chat on the web. This is the other way, with Blender's window and VS Code, in case it is wanted one day.

## Once

1. **Install** [Blender 5.2 LTS](https://www.blender.org/releases/5-2/) and [VS Code](https://code.visualstudio.com/).
2. **In Blender,** open *Edit > Preferences* and do three things:
   - *System:* allow online access.
   - *Get Extensions > Repositories > + > Add Remote Repository:* enter `https://lab.blender.org/`. Then search for "MCP" and install it.
   - *Add-ons > MCP:* start the server, and switch on the automatic start.
3. **In VS Code,** open *Extensions*, search for "Claude Code" by Anthropic, and install it.
4. **Open the project:** *File > Open Folder*, and choose this folder, `hatch-game`. If VS Code asks whether you trust it, say yes.
5. **Open Claude:** click *Claude Code* in the bar at the very bottom, and sign in with your Claude subscription.
6. **Paste this,** and say yes to what it wants to install:

   > Read CLAUDE.md and work as the orchestrator. Do milestone 0, part A, and stop.

7. **Start a new conversation** and type `/mcp`. `blender` should be *Connected*. If Claude Code asks whether it may use it, allow it. If it isn't in the list, click *Add server* and enter the command that Claude gave you in step 6.
8. **Paste this:**

   > Work as the orchestrator. Do milestone 0, part B, and stop.

   When a wooden cube turns in Chrome, everything works.

## Good to know

- **How often Claude asks:** click the name of the mode at the bottom of the chat. *Manual* asks before every change and most commands. *Auto* goes on by itself, and a second model checks most actions.
- **Who is working:** `/tasks` shows the agents that are busy.
- **Safety:** through its MCP server, Claude runs Python inside Blender without anything in between. Save and close your other Blender files first.
- **One at a time:** Blender listens to one program. Don't use the Blender connector in the Claude app while Claude Code is working.
- **The right server:** the official one is from Blender Lab. A project on PyPI has the same name, `blender-mcp`, and is something else.
- **Your chats stay behind.** Claude Code doesn't read the memory or the chats of claude.ai by itself. What it needs from there is in `docs/`.
- **Models:** the two builders use Opus and the auditor uses Sonnet. To change that, edit the line `model:` in the files under `.claude/agents`.
- **If Blender can't be connected,** the build goes on without it. The same scripts run without Blender's window. You just can't watch.

# For the orchestrator

## Milestone 0, part A: the user's computer

Do this yourself, once. Skip what is there already. Rust and tailzap are not needed yet.

1. `git init`, and a first commit with the files of this folder.
2. Look for `git`, `node`, `uv` and Blender 5.2. Tell the user what is missing and how you would install it, and wait for a yes. After an installation on Windows, VS Code has to be closed and opened once, or it doesn't find the new programs.
3. Get the official Blender MCP server: `git clone https://projects.blender.org/lab/blender_mcp.git tools/blender_mcp`. Read its README. If it says something else than step 4, the README is right.
4. Write `.mcp.json`, with the full path of this folder:

   ```json
   {
     "mcpServers": {
       "blender": {
         "command": "uv",
         "args": ["--directory", "FULL/PATH/hatch-game/tools/blender_mcp/mcp", "run", "blender-mcp"]
       }
     }
   }
   ```

   On Windows, `uv` and `blender` may need their full path too.
5. Tell the user: start the MCP server inside Blender, open a new conversation in this folder, type `/mcp`, and allow the server `blender` if asked. New servers are only loaded at the start. Give them the full command from step 4 in one line too. In VS Code they can enter it by hand under `/mcp`, *Add server*, if `blender` doesn't show up.

If Blender doesn't answer after that, don't spend the day on it. The scripts also run without the window, as section 10 of the plan says. Tell the user what is lost: they can't watch.
