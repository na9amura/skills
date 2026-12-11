# Agent skills

This repository contains reusable skills for AI agents. Each skill lives in its
own directory under `skills/` and provides instructions in a `SKILL.md` file.

## Available skills

- [skill-creator](skills/skill-creator/SKILL.md) — create or update an agent skill.

## Using a skill

Copy the desired skill directory, including its `SKILL.md` and any supporting
files, into your agent's skills directory. The location and discovery behavior
depend on the agent; consult its documentation. For example:

```sh
cp -R skills/skill-creator /path/to/agent/skills/
```

Create the destination directory first if it does not exist. Restart or reload
the agent if required by that agent.

## Adding a skill

Create `skills/<skill-name>/SKILL.md` with YAML frontmatter containing a `name`
matching the directory name and a `description` explaining what the skill does
and when to use it. Use lowercase letters, numbers, and single hyphens for the
name. Follow the frontmatter with concise instructions for the agent.

Keep any supporting scripts, references, or assets inside the skill directory
and reference them from `SKILL.md` using relative paths. Review the instructions
and supporting files before installing or running a skill.
