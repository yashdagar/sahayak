import re
from datetime import date

from sahayak.forms.definitions import FormField

PHONE = re.compile(r"[6-9]\d{9}")
IFSC = re.compile(r"[A-Z]{4}0[A-Z0-9]{6}")
ACCOUNT = re.compile(r"\d{9,18}")


class FieldError(ValueError):
    def __init__(self, field: str, en: str, hi: str) -> None:
        super().__init__(en)
        self.field = field
        self.en = en
        self.hi = hi


def clean(field: FormField, raw: object, today: date) -> object:
    def fail(en: str, hi: str) -> FieldError:
        return FieldError(field.id, en, hi)

    if raw is None or (isinstance(raw, str) and not raw.strip()):
        raise fail("This cannot be empty.", "यह खाली नहीं हो सकता।")
    text = str(raw).strip()
    match field.kind:
        case "text":
            if len(text) > 120:
                raise fail("This is too long.", "यह बहुत लंबा है।")
            return re.sub(r"\s+", " ", text)
        case "number":
            try:
                number = float(text)
            except ValueError:
                raise fail("Enter a number.", "संख्या बताइए।") from None
            low = 0 if field.min is None else field.min
            if number < low or (field.max is not None and number > field.max):
                raise fail("This number is outside what the form allows.", "यह संख्या सही नहीं लगती।")
            return int(number) if number.is_integer() else number
        case "boolean":
            if isinstance(raw, bool):
                return raw
            if text.lower() in {"true", "false"}:
                return text.lower() == "true"
            raise fail("Answer yes or no.", "हाँ या नहीं में बताइए।")
        case "choice":
            if text.lower() not in field.choices:
                raise fail(f"Choose one of: {', '.join(field.choices)}.", "दिए गए विकल्पों में से चुनिए।")
            return text.lower()
        case "date":
            try:
                value_date = date.fromisoformat(text)
            except ValueError:
                raise fail("Enter the date as YYYY-MM-DD.", "तारीख सही से बताइए।") from None
            if value_date > today:
                raise fail("This date is in the future.", "यह तारीख आगे की है।")
            return value_date.isoformat()
        case "phone":
            digits = re.sub(r"\D", "", text)
            if len(digits) == 12 and digits.startswith("91"):
                digits = digits[2:]
            if not PHONE.fullmatch(digits):
                raise fail(
                    "Enter a 10 digit mobile number starting with 6 to 9.",
                    "6 से 9 से शुरू होने वाला 10 अंकों का मोबाइल नंबर बताइए।",
                )
            return digits
        case "account":
            digits = re.sub(r"[\s-]", "", text)
            if not ACCOUNT.fullmatch(digits):
                raise fail(
                    "A bank account number has 9 to 18 digits.",
                    "बैंक खाता संख्या 9 से 18 अंकों की होती है।",
                )
            return digits
        case "ifsc":
            code = text.upper().replace(" ", "")
            if not IFSC.fullmatch(code):
                raise fail(
                    "An IFSC code looks like SBIN0001234.",
                    "IFSC कोड ऐसा होता है: SBIN0001234।",
                )
            return code


def mask(field: FormField, value: object) -> object:
    if not field.sensitive or value is None:
        return value
    return mask_text(str(value))


def mask_text(text: str) -> str:
    return "X" * max(0, len(text) - 4) + text[-4:]
