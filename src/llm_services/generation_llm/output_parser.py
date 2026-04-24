from __future__ import annotations
import json
import re
from typing import List


class SpiceOutputParser:
    def parse_spice_lines(self, raw: str) -> List[str]:
        raw = (raw or "").strip()
        if not raw:
            return []

        obj = self._try_load_json(raw)
        if isinstance(obj, dict) and isinstance(obj.get("spiceCode"), list):
            lines = [str(x).strip() for x in obj["spiceCode"] if str(x).strip()]
            return self._normalize(lines)

        m = re.search(r"\{.*\}", raw, flags=re.DOTALL)
        if m:
            obj2 = self._try_load_json(m.group(0))
            if isinstance(obj2, dict) and isinstance(obj2.get("spiceCode"), list):
                lines = [str(x).strip() for x in obj2["spiceCode"] if str(x).strip()]
                return self._normalize(lines)

        lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
        return self._normalize(lines)

    def _try_load_json(self, s: str):
        try:
            return json.loads(s)
        except Exception:
            return None

    def _normalize(self, lines: List[str]) -> List[str]:
        cleaned = []
        for ln in lines:
            ln = ln.strip().strip(",")
            cleaned.append(ln)

        if cleaned and cleaned[-1].lower() != ".end":
            cleaned.append(".end")
        return cleaned
