"""
Skill Injector - Inject skills into system prompts.

Injects active and matching skills into the LLM's system prompt.
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.skills.base import Skill
    from harness.skills.registry import SkillRegistry

logger = logging.getLogger(__name__)


@dataclass
class InjectionConfig:
    """
    Configuration for skill injection.

    Controls how skills are injected into system prompts.
    """

    max_skills_per_prompt: int = 5
    max_skill_length: int = 0  # 0 = no limit, user controls via logging
    warn_skill_length: int = 8000  # Log warning if skill exceeds this length
    inject_method: str = "append"  # append, prepend, section
    skill_separator: str = "\n\n---\n\n"


class SkillInjector:
    """
    Skill injector for system prompts.

    Injects relevant skills into the system prompt based on:
    - User input matching
    - Currently active skills
    """

    def __init__(
        self,
        registry: SkillRegistry,
        config: InjectionConfig | None = None,
    ):
        """
        Initialize injector.

        Args:
            registry: Skill registry to use
            config: Injection configuration
        """
        self.registry = registry
        self.config = config or InjectionConfig()

    def select_skills(self, user_input: str | None = None) -> list[Skill]:
        """Select the skills injected for this turn (active + matched, capped).

        This is the single source of truth shared by prompt injection and
        model-visible tool filtering, so both always agree on the skill set.
        """
        matching_skills = self.registry.find_matching_skills(user_input or "")
        active_skills = self.registry.get_active_skills()
        merged = list(
            {s.name: s for s in matching_skills + active_skills}.values()
        )
        selected = merged[: self.config.max_skills_per_prompt]
        logger.debug(
            "[SkillInjector] matched=%s active=%s selected=%s",
            [s.name for s in matching_skills],
            [s.name for s in active_skills],
            [s.name for s in selected],
        )
        return selected

    def inject_skills(
        self,
        system_prompt: str,
        user_input: str,
        context: dict | None = None,
    ) -> str:
        """
        Inject skills into system prompt.

        Args:
            system_prompt: Original system prompt
            user_input: User's input text
            context: Optional context dictionary

        Returns:
            System prompt with skills injected
        """
        all_skills = self.select_skills(user_input)

        if not all_skills:
            logger.debug(f"No skills matched for input: {user_input[:50]}...")
            return system_prompt

        logger.info(f"Injecting {len(all_skills)} skills: {[s.name for s in all_skills]}")

        # Build skill prompts
        skill_prompts = []
        for skill in all_skills:
            skill_prompt = self._format_skill(skill)

            # Check length and log warning if too long (but don't truncate)
            skill_len = len(skill_prompt)
            if self.config.warn_skill_length > 0 and skill_len > self.config.warn_skill_length:
                logger.warning(
                    f"Skill '{skill.name}' is {skill_len} chars "
                    f"(>{self.config.warn_skill_length}). "
                    f"Consider shortening for better LLM performance."
                )

            # Only truncate if max_skill_length is explicitly set (> 0)
            if self.config.max_skill_length > 0 and skill_len > self.config.max_skill_length:
                skill_prompt = skill_prompt[: self.config.max_skill_length] + "\n...[truncated]"
                logger.warning(
                    f"Skill '{skill.name}' truncated from {skill_len} "
                    f"to {self.config.max_skill_length} chars"
                )

            skill_prompts.append(skill_prompt)

        combined_skills = self.config.skill_separator.join(skill_prompts)

        # Inject based on method
        if self.config.inject_method == "append":
            return system_prompt + self.config.skill_separator + combined_skills
        elif self.config.inject_method == "prepend":
            return combined_skills + self.config.skill_separator + system_prompt
        elif self.config.inject_method == "section":
            return f"{system_prompt}\n\n# Active Skills\n\n{combined_skills}"
        else:
            return system_prompt + self.config.skill_separator + combined_skills

    def _format_skill(self, skill: Skill) -> str:
        """
        Format a skill for injection.

        Args:
            skill: Skill to format

        Returns:
            Formatted skill string
        """
        # Add skill directory path info
        skill_dir_info = ""
        if skill.source_path:
            skill_dir = Path(skill.source_path).parent
            skill_dir_info = f"\n\n**Skill Directory**: `{skill_dir}`"

        tools_section = ""
        if skill.tools.allowed:
            tools_section = f"\n\n### Available Tools\n{', '.join(skill.tools.allowed)}"
        elif skill.tools.restricted:
            tools_section = f"\n\n### Restricted Tools\n{', '.join(skill.tools.restricted)}"

        return f"""## Skill: {skill.name}

{skill.description}{skill_dir_info}{tools_section}

{skill.content}"""

    def get_tool_filter(
        self,
        user_input: str | None = None,
    ) -> Callable[[str], bool]:
        """Return a filter for model-visible tools.

        The filter mirrors the skills actually injected this turn: a tool must
        be allowed by every selected skill. No selected skills means no
        narrowing. This is an **exposure** filter, not authorization — the
        governance gateway remains the hard gate.
        """
        skills = self.select_skills(user_input)
        if not skills:
            return lambda _tool_name: True
        return lambda tool_name: self.registry.is_tool_allowed_by(
            skills, tool_name
        )

    def get_injection_preview(
        self,
        system_prompt: str,
        user_input: str,
    ) -> dict:
        """
        Get preview of what would be injected.

        Args:
            system_prompt: Original system prompt
            user_input: User's input text

        Returns:
            Dictionary with injection details
        """
        matching = self.registry.find_matching_skills(user_input)
        active = self.registry.get_active_skills()
        selected = self.select_skills(user_input)

        return {
            "matching_skills": [s.name for s in matching],
            "active_skills": [s.name for s in active],
            "total_to_inject": len(selected),
            "skill_names": [s.name for s in selected],
            "original_prompt_length": len(system_prompt),
            "estimated_injected_length": len(self.inject_skills(system_prompt, user_input)),
        }
