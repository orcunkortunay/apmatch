"""Company profile: everything that differs between two customers lives here, not in code.

A company is a folder with `company.yaml`, a `policies/` directory of Markdown files and, if needed,
a `plugins.py`. Unknown keys are errors, so a typo in a setting never goes unnoticed.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import Field, ValidationError, model_validator

from .models import Model, Severity


class CompanyInfo(Model):
    id: str
    name: str
    legal_names: list[str] = Field(default_factory=list, description="Names accepted as the invoiced party")
    country: str | None = Field(None, description="Two letters, e.g. DE. Needed to check VAT from other countries")
    base_currency: str = "EUR"
    fx_rates: dict[str, Decimal] = Field(
        default_factory=dict,
        description="Units of base currency per unit of foreign currency. Used for approval limits only.",
    )


class TableConfig(Model):
    source: str = Field(description="CSV file name, or an SQL query / table name")
    columns: dict[str, str] = Field(default_factory=dict, description="our field -> their column")
    values: dict[str, dict[str, Any]] = Field(
        default_factory=dict, description="our field -> {their value: our value}"
    )
    defaults: dict[str, Any] = Field(default_factory=dict)


class DataConfig(Model):
    connector: str = Field("csv", description="csv, sql, or 'module:Class' for a custom connector")
    location: str = Field(
        "data", description="Folder for csv, database file for sql, relative to the company"
    )
    delimiter: str = ","
    encoding: str = "utf-8-sig"
    decimal_separator: Literal[".", ","] = "."
    date_format: str | None = None
    list_separator: str = "|"
    tables: dict[str, TableConfig]
    options: dict[str, Any] = Field(default_factory=dict, description="Passed to custom connectors")


class UnitConversion(Model):
    """1 `from_unit` = `factor` x `to_unit`, optionally for one item only."""

    from_unit: str
    to_unit: str
    factor: Decimal = Field(gt=0)
    sku: str | None = None


class MatchingConfig(Model):
    mode: Literal["three_way", "two_way"] = Field(
        "three_way", description="three_way also compares with goods receipts"
    )
    auto_score: float = Field(85, description="Line match score accepted without a person")
    min_score: float = Field(60, description="Below this a line counts as not on the order")
    unit_aliases: dict[str, list[str]] = Field(default_factory=dict)
    unit_conversions: list[UnitConversion] = Field(default_factory=list)


class Tolerances(Model):
    """A variance passes only if it is inside every limit that is set."""

    price_pct: Decimal = Decimal("0")
    price_abs: Decimal | None = Field(None, description="Max extra cost per order line, in invoice currency")
    quantity_pct: Decimal = Field(Decimal("0"), description="Accepted above the ordered quantity")
    received_pct: Decimal = Field(Decimal("0"), description="Accepted above the received quantity")
    rounding_abs: Decimal = Decimal("0.05")
    charges_abs: Decimal = Field(Decimal("0"), description="Max total of charges that are not on the order")


class ToleranceOverride(Model):
    vendors: list[str] = Field(default_factory=list)
    categories: list[str] = Field(default_factory=list)
    set: dict[str, Decimal | None]


class TaxConfig(Model):
    allowed_rates: list[Decimal] = Field(default_factory=list, description="Percent. Empty: any rate")


class CheckSetting(Model):
    enabled: bool = True
    severity: Severity | None = None
    owner: str | None = None
    params: dict[str, Any] = Field(default_factory=dict)
    policy: str | None = Field(None, description="'file.md#Section' to cite instead of searching")


class Condition(Model):
    field: str
    op: Literal["==", "!=", ">", ">=", "<", "<=", "in", "not_in", "contains", "is_empty", "not_empty"]
    value: Any = None


class CustomRule(Model):
    id: str
    message: str
    when: list[Condition] = Field(min_length=1, description="All conditions must hold")
    severity: Severity = Severity.REVIEW
    owner: str = "finance"
    confirm: bool = Field(
        False, description="For rules that look for words: the model may say that the rule does not apply"
    )

    @model_validator(mode="after")
    def _no_say_on_blocks(self) -> CustomRule:
        if self.confirm and self.severity is Severity.BLOCK:
            raise ValueError(f"custom rule '{self.id}': 'confirm' is not allowed with severity 'block'")
        return self


class ApprovalLevel(Model):
    up_to: Decimal | None = Field(description="Limit in base currency, null for no limit")
    role: str


class ApprovalConfig(Model):
    levels: list[ApprovalLevel] = Field(min_length=1)
    override_role: str | None = Field(
        None, description="Who may approve against a 'reject' recommendation. Default: the highest level"
    )
    four_eyes: bool = Field(
        False, description="Whoever added an invoice may not approve it. Needs a login, because names must be certain"
    )

    @model_validator(mode="after")
    def _ordered(self) -> ApprovalConfig:
        limits = [level.up_to for level in self.levels]
        if limits[-1] is not None or None in limits[:-1]:
            raise ValueError("the last approval level, and only the last, must have 'up_to: null'")
        numbers = [x for x in limits if x is not None]
        if numbers != sorted(set(numbers)):
            raise ValueError("approval levels must be in ascending order")
        if self.override_role and self.override_role not in self.roles:
            raise ValueError("override_role must be one of the approval levels")
        return self

    @property
    def roles(self) -> list[str]:
        """From the lowest to the highest."""
        return [level.role for level in self.levels]


class Prices(Model):
    """USD per million tokens."""

    input: Decimal = Field(ge=0)
    output: Decimal = Field(ge=0)


class LLMConfig(Model):
    mode: Literal["auto", "off", "required"] = Field(
        "auto", description="auto: use the LLM when credentials exist, otherwise work without it"
    )
    model: str = "claude-opus-5-6"
    extraction_effort: Literal["low", "medium", "high"] = "low"
    investigation_effort: Literal["low", "medium", "high"] = "medium"
    investigate: Literal["exceptions", "always", "never"] = "exceptions"
    judge_meaning: bool = Field(
        True, description="Let the model pair lines with order lines if the words differ, and confirm word rules"
    )
    second_check: Literal["approvals", "never"] = Field(
        "approvals", description="Let the model judge every invoice that the rules would approve"
    )
    second_check_effort: Literal["low", "medium", "high"] = "medium"
    max_steps: int = Field(8, ge=1, le=20)
    prices: Prices | None = Field(None, description="Of this model. Only used to show the cost on the Figures page")
    guidance: str = Field("", description="Company-specific notes added to the agent's instructions")


class LayoutConfig(Model):
    """Extra labels for the offline PDF reader, on top of the built-in English ones."""

    labels: dict[str, list[str]] = Field(default_factory=dict)
    columns: dict[str, list[str]] = Field(default_factory=dict)
    decimal_separator: Literal[".", ","] | None = None
    date_format: str | None = None


class CompanyProfile(Model):
    company: CompanyInfo
    data: DataConfig
    matching: MatchingConfig = Field(default_factory=MatchingConfig)
    tolerances: Tolerances = Field(default_factory=Tolerances)
    tolerance_overrides: list[ToleranceOverride] = Field(default_factory=list)
    tax: TaxConfig = Field(default_factory=TaxConfig)
    checks: dict[str, CheckSetting] = Field(default_factory=dict)
    custom_rules: list[CustomRule] = Field(default_factory=list)
    approval: ApprovalConfig
    llm: LLMConfig = Field(default_factory=LLMConfig)
    layout: LayoutConfig = Field(default_factory=LayoutConfig)
    root: Path = Field(default=Path("."), exclude=True)

    @model_validator(mode="after")
    def _overrides_are_valid(self) -> CompanyProfile:
        for override in self.tolerance_overrides:
            unknown = set(override.set) - set(Tolerances.model_fields)
            if unknown:
                raise ValueError(f"unknown tolerance in override: {', '.join(sorted(unknown))}")
            if not override.vendors and not override.categories:
                raise ValueError("a tolerance override needs 'vendors' or 'categories'")
        return self

    def tolerances_for(self, vendor_id: str | None, category: str | None) -> Tolerances:
        """Category overrides apply first, then vendor overrides, so the specific one wins."""
        values = self.tolerances.model_dump()
        for override in self.tolerance_overrides:
            if category and category in override.categories:
                values.update(override.set)
        for override in self.tolerance_overrides:
            if vendor_id and vendor_id in override.vendors:
                values.update(override.set)
        return Tolerances(**values)


class ConfigError(Exception):
    pass


def load_profile(folder: Path) -> CompanyProfile:
    path = folder / "company.yaml"
    if not path.is_file():
        raise ConfigError(f"{path} not found")
    try:
        raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
        profile = CompanyProfile(**raw)
    except yaml.YAMLError as exc:
        raise ConfigError(f"{path} is not valid YAML: {exc}") from exc
    except (ValidationError, TypeError) as exc:
        if isinstance(exc, ValidationError):
            lines = [f"  {'.'.join(map(str, e['loc'])) or 'file'}: {e['msg']}" for e in exc.errors()]
            raise ConfigError(f"{path} has problems:\n" + "\n".join(lines)) from exc
        raise ConfigError(f"{path} has problems: {exc}") from exc
    profile.root = folder.resolve()
    if profile.company.id != folder.name:
        raise ConfigError(f"{path}: company.id '{profile.company.id}' must equal folder '{folder.name}'")
    return profile


def list_companies(root: Path) -> list[str]:
    if not root.is_dir():
        return []
    return sorted(p.name for p in root.iterdir() if (p / "company.yaml").is_file() and p.name[0] not in "_.")
