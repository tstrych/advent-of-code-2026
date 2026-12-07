"""Fixed formats, not meant to be tuned: report column widths and the fixed notes the tools print.

They live here only so no module repeats a literal; changing one changes how a report looks, never what a tool does.
"""

from __future__ import annotations

from pydantic import PositiveInt

from config.sections.solving import Section


class FormatSettings(Section):
    """Column widths of the e-mail's usage tables and the notes advent-of-code-measure-scaling appends to its fit."""

    usage_model_column_width: PositiveInt = 18
    role_column_width: PositiveInt = 15
    token_column_width: PositiveInt = 11
    kind_column_width: PositiveInt = 12
    scale_too_fast_note: str = " | too fast to fit — use bigger sizes"
    scale_accelerating_note: str = " ACCELERATING (exponential/state blow-up?)"
