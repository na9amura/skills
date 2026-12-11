---
name: skill-creator
description: Create or update reusable agent skills. Use when asked to add, revise, or organize a skill in this repository.
---

# Skill creator

1. Clarify the task the skill should support and when an agent should use it.
2. Create or update `skills/<skill-name>/SKILL.md`. Use a lowercase,
   hyphen-separated name that matches the directory name.
3. Add YAML frontmatter with `name` and a `description` that states both what
   the skill does and when to use it.
4. Write focused, actionable instructions. Include supporting files only when
   needed, keep them in the skill directory, and link to them with relative paths.
5. Review the skill for clarity and safety, and verify any commands or
   references it includes.
