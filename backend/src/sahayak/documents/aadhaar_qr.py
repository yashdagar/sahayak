import gzip
import zlib

from sahayak.documents.records import DocRecord, DocType, Source

DELIMITER = 255
FIELDS = 16


class QrError(ValueError):
    pass


def _unpack(payload: str) -> bytes:
    if not payload.strip().isdigit():
        raise QrError("The code is not an Aadhaar secure QR.")
    raw = int(payload).to_bytes((int(payload).bit_length() + 7) // 8, "big")
    for opener in (gzip.decompress, zlib.decompress):
        try:
            return opener(raw)
        except (OSError, zlib.error):
            continue
    raise QrError("The code could not be opened.")


def read_secure_qr(payload: str) -> DocRecord:
    """Reads the name, year of birth, gender, state and last four digits from a secure QR.

    The QR never holds the full number, and only the last four digits are kept."""
    data = _unpack(payload)
    parts = data.split(bytes([DELIMITER]), FIELDS)
    if len(parts) < FIELDS:
        raise QrError("The code is shorter than an Aadhaar secure QR.")
    text = [p.decode("utf-8", errors="replace").strip() for p in parts[:FIELDS]]
    reference, name, dob, gender = text[1], text[2], text[3], text[4]
    year = _year(dob)
    address = ", ".join(p for p in (text[9], text[10], text[7], text[6], text[12], text[15]) if p)
    return DocRecord(
        doc=DocType.aadhaar,
        source=Source.qr,
        name=name or None,
        year_of_birth=year,
        gender={"m": "male", "f": "female", "t": "other"}.get(gender.lower()[:1]),
        address=address or None,
        last4=reference[:4] if reference[:4].isdigit() else None,
    )


def _year(dob: str) -> int | None:
    for piece in dob.replace("/", "-").split("-"):
        if len(piece) == 4 and piece.isdigit():
            return int(piece)
    return None
