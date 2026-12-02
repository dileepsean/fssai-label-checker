"""Reader options that the regulations themselves make conditional."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class CheckOptions:
    """How to treat facts the label text cannot settle on its own.

    surface: unknown | front | full
    package_area: standard | up_to_100 | under_30
        up_to_100 applies the regulation 8(1) exemptions.
        under_30 also applies regulation 8(1)(a) for the dates.
    imported: auto | yes | no
    nutrition_exempt: auto | yes | no
    non_retail: regulation 10 container, not a retail pack.
    """

    surface: str = "unknown"
    package_area: str = "standard"
    imported: str = "auto"
    nutrition_exempt: str = "auto"
    non_retail: bool = False

    def normalised(self) -> "CheckOptions":
        surface = self.surface if self.surface in {"unknown", "front", "full"} else "unknown"
        area = self.package_area if self.package_area in {"standard", "up_to_100", "under_30"} else "standard"
        imported = self.imported if self.imported in {"auto", "yes", "no"} else "auto"
        nutrition = self.nutrition_exempt if self.nutrition_exempt in {"auto", "yes", "no"} else "auto"
        return CheckOptions(
            surface=surface,
            package_area=area,
            imported=imported,
            nutrition_exempt=nutrition,
            non_retail=bool(self.non_retail),
        )

    @property
    def small_pack(self) -> bool:
        return self.package_area in {"up_to_100", "under_30"}

    @property
    def tiny_pack(self) -> bool:
        return self.package_area == "under_30"
