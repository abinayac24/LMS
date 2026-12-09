"""Refusal type shared by every stage. A refusal stops the conversion and no package is produced."""


class ConversionRefused(Exception):
    """The backup (or the run) is unsafe or unusable. ``code`` is a stable upper-case identifier."""

    def __init__(self, code: str, message: str, where: str | None = None) -> None:
        super().__init__(f"{code}: {message}" + (f" ({where})" if where else ""))
        self.code = code
        self.message = message
        self.where = where

    def as_dict(self) -> dict[str, str | None]:
        return {"code": self.code, "message": self.message, "where": self.where}
