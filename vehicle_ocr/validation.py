"""Categorical checks, not registry verification or recognition confidence."""
import re

VERSION = "field-rules/1"
FIELDS = {
    "front": ("owner_name", "national_id", "vin", "plate"),
    "back": ("usage", "system", "type", "model_year", "capacity", "fuel_type",
             "color", "engine_number", "chassis_number", "body_number", "serial_number"),
}
ALL_FIELDS = {key for fields in FIELDS.values() for key in fields}
_PATTERN_TOKEN = re.compile(r"(?:[A-Za-z0-9_/-]|\[[A-Za-z0-9-]+\]|\\[dw./-])(?:\{[1-9][0-9]?\})?")


def safe_identifier_pattern(pattern):
    """Fixed-width regex subset; no nested/variable repeats or alternation."""
    if not isinstance(pattern, str) or not 1 <= len(pattern) <= 128:
        return False
    position = 0
    while position < len(pattern):
        token = _PATTERN_TOKEN.match(pattern, position)
        if token is None:
            return False
        position = token.end()
    return True


def check(rule, outcome, dimension="structural", **evidence):
    return {"ruleId": rule, "version": VERSION, "outcome": outcome,
            "dimension": dimension, "evidence": evidence}


def validate(field, value, rules=None):
    rules = rules or {}
    checks, components = [], None
    if not value:
        return {"version": VERSION, "status": "indeterminate", "checks": [
            check("visible_value", "indeterminate")], "authoritativeVerification": "not_run"}
    checks.append(check("visible_value", "pass"))
    if field == "national_id":
        if rules.get("nationalIdKind") != "personal10":
            checks.append(check("national_id_kind_unconfirmed", "not_run", "semantic"))
        else:
            valid = bool(re.fullmatch(r"[0-9]{10}", value))
            checks.append(check("personal_id_10_digits", "pass" if valid else "fail"))
            if valid:
                remainder = sum(int(value[i]) * (10 - i) for i in range(9)) % 11
                valid = len(set(value)) > 1 and int(value[-1]) == (remainder if remainder < 2 else 11 - remainder)
                checks.append(check("personal_id_mod11", "pass" if valid else "fail",
                                    scope="checksum_only_not_identity"))
    elif field == "vin":
        valid = bool(re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", value))
        checks.append(check("vin_17_character_structure", "pass" if valid else "fail",
                            scope="ISO_style_structure_not_global_check_digit"))
        # A check digit is NOT required globally. Enable only for a documented
        # jurisdiction/template whose rule explicitly requires it.
        if valid and rules.get("vinCheckDigit") == "north_america":
            table = dict(zip("ABCDEFGHJKLMNPRSTUVWXYZ", (1, 2, 3, 4, 5, 6, 7, 8, 1, 2, 3, 4, 5, 7, 9, 2, 3, 4, 5, 6, 7, 8, 9)))
            weights = (8, 7, 6, 5, 4, 3, 2, 10, 0, 9, 8, 7, 6, 5, 4, 3, 2)
            total = sum((int(c) if c.isdigit() else table[c]) * w for c, w in zip(value, weights)) % 11
            checks.append(check("north_american_vin_check_digit",
                                "pass" if value[8] == ("X" if total == 10 else str(total)) else "fail"))
    elif field == "plate":
        if rules.get("plateGrammar") != "ir_civilian_demo":
            checks.append(check("plate_jurisdiction_unconfirmed", "not_run", "semantic"))
        else:
            match = re.fullmatch(r"([0-9]{2})\s+([ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی])\s+([0-9]{3})\s+([0-9]{2})", value)
            checks.append(check("ir_civilian_demo_four_components", "pass" if match else "fail",
                                scope="synthetic_civilian_subset_not_all_Iranian_plates"))
            if match:
                components = dict(zip(("left", "letter", "middle", "region"), match.groups()))
    elif field == "model_year":
        year = rules.get("year")
        if not year:
            checks.append(check("model_year_calendar_unconfirmed", "not_run", "semantic"))
        else:
            valid = bool(re.fullmatch(r"[0-9]{4}", value))
            checks.append(check("year_four_digits", "pass" if valid else "fail"))
            if valid:
                checks.append(check("configured_year_range",
                                    "pass" if year["min"] <= int(value) <= year["max"] else "fail",
                                    "semantic", calendar=year["calendar"], minimum=year["min"], maximum=year["max"]))
    elif field == "capacity":
        # Meaning, units and permissible ranges are not established by a label.
        checks.append(check("capacity_semantics_unconfirmed", "not_run", "semantic"))
    elif field in {"engine_number", "chassis_number", "body_number", "serial_number"}:
        checks.append(check("identifier_nonempty", "pass"))
        pattern = rules.get("manufacturerPatterns", {}).get(field)
        if pattern:
            if not safe_identifier_pattern(pattern["pattern"]):
                raise ValueError("Unsupported manufacturer pattern grammar")
            checks.append(check("documented_manufacturer_pattern",
                                "pass" if re.fullmatch(pattern["pattern"], value) else "fail",
                                reference=pattern["source"]))
        else:
            checks.append(check("manufacturer_pattern_unavailable", "not_run", "semantic"))
    elif field == "owner_name":
        valid = any(c.isalpha() for c in value) and not any(c.isdigit() for c in value)
        checks.append(check("name_text_plausibility", "pass" if valid else "fail", "semantic"))
    else:
        vocabulary = rules.get("vocabularies", {}).get(field)
        if vocabulary is None:
            checks.append(check("controlled_vocabulary_unavailable", "not_run", "semantic"))
        else:
            checks.append(check("configured_vocabulary", "pass" if value in vocabulary else "fail",
                                "semantic", vocabularySource=rules.get("source", "unconfirmed")))
    outcomes = {item["outcome"] for item in checks}
    status = "fail" if "fail" in outcomes else ("indeterminate" if outcomes & {"not_run", "indeterminate"} else "pass")
    return {"version": VERSION, "status": status, "checks": checks, "components": components,
            "authoritativeVerification": "not_run"}


def compatibility(fields, rules):
    system = fields.get("system", {}).get("normalizedCandidate")
    vehicle_type = fields.get("type", {}).get("normalizedCandidate")
    allowed = rules.get("systemTypeCompatibility")
    if not allowed or not system or not vehicle_type or system not in allowed:
        return check("system_type_compatibility", "not_run", "semantic")
    return check("system_type_compatibility", "pass" if vehicle_type in allowed[system] else "fail", "semantic",
                 source=rules.get("source", "unconfirmed"))
