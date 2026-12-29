"""What a PDF's properties say of its title and author, and what of it is neither (v1-e09-t88).

The program that made a file often fills its properties in: the title with the name of the file it was made
from ("Microsoft Word - draft7.docx", "Report_final.indd"), and the author with the office that the writer's
copy is registered to, after a slash ("Mara Quell/HARBOR").
"""

from __future__ import annotations

import re
from typing import Final

from debate_core.retrieval.person_names import reads_as_a_person

__all__ = ["authors_field", "is_a_file_name"]

_FILE_NAME: Final = re.compile(
    r"microsoft\s+(?:office\s+)?(?:word|powerpoint|excel|publisher)\s+-\s.*"
    r"|.*\S\.(?:docx?|docm|dotx?|rtf|odt|wpd|pdf|indd|indb|qxd|qxp|pptx?|xlsx?|pub|tex|dvi|txt)",
    re.IGNORECASE,
)


def is_a_file_name(title: str) -> bool:
    """Whether `title` is the name of a file, or a program's name before one."""
    return _FILE_NAME.fullmatch(title.strip()) is not None


def authors_field(author: str) -> str:
    """`author` without an institution after a slash. A second person after one stays."""
    first, *others = (part.strip() for part in author.split("/"))
    return " and ".join((first, *(other for other in others if reads_as_a_person(other))))
