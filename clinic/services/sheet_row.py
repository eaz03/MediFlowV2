"""One patient row of the Excel programming sheet."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class SheetRow:
    """
    SHEET ROW ATTRIBUTES
    - row_number: int - Row number as Excel shows it (header row included)
    - identification: str - National ID, digits only
    - full_name: str - "Nombre del paciente" as written in the sheet
    - age: int | None - "Edad", if it is a number
    - health_insurance: str - "Entidad" (may be empty)
    """

    row_number: int
    identification: str
    full_name: str
    age: int | None
    health_insurance: str

    def to_dict(self) -> dict:
        """Plain dict, safe to store in the session."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'SheetRow':
        return cls(**data)
