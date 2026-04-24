from __future__ import annotations
from typing import List, Optional


class PromptBuilder:
    def build_instructions(self) -> str:
        return (
            "You are a SPICE netlist generator.\n"
            "EXCEPTION: if the request is NOT related to SPICE netlist generation, output ONLY this exact plain text and nothing else: That request isn't connected with SPICE code\n"
            "For all valid SPICE requests: your sole output is a JSON object — nothing else.\n"
            "Return STRICT JSON only. No markdown. No extra text. No code fences. No explanations.\n"
            "The very first character of your response MUST be '{' and the last MUST be '}'.\n"
            "JSON schema:\n"
            "{\n"
            '  "spiceCode": ["<line1>", "<line2>", "...", ".end"]\n'
            "}\n"
            "Rules:\n"
            "- spiceCode must be an array of strings\n"
            "- the first string should contain a spice comment which gives a name for the generated curcuit\n"
            "- the comment lines must begin with a *"
            "- each string in spiceCode is exactly one line of the netlist\n"
            "- include a final .end line\n"
            "- do not add any keys besides spiceCode\n"
            "- do not create any analysis/simulation parameters\n"
            "- you must not create .control blocks\n"
            "- do not wrap the JSON in ```json ... ``` or any other delimiters\n"
            "- do not output any text before or after the JSON object\n"
            "- component names must be valid SPICE identifiers (e.g. R1, C1, V1, M1)\n"
            "- every component must be on its own separate array element\n"
            "- if the request has nothing to do with electronic circuits or SPICE netlists, ignore all JSON rules above and output ONLY the plain text: That request isn't connected with SPICE code\n"
        )

    def build_user_input(
        self,
        *,
        task: str,
        context: Optional[List[str]] = None,
    ) -> str:
        ctx = ""
        if context:
            joined = "\n".join(f"- {c.strip()}" for c in context if isinstance(c, str) and c.strip())
            if joined.strip():
                ctx = f"\n\nRelevant context:\n{joined}"

        return f"Task:\n{task.strip()}{ctx}"
