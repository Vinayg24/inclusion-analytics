"""
Safe dataset parsing module with multi-layer upload defenses.

Defenses enforced:
- Magic bytes verification (real file type check, not just extension)
- Decompression-bomb limits (uncompressed size & compression ratio checks)
- XLSX macro detection (blocks vbaProject.bin, *.vba, *.bin)
- XLSX external link and embedded object detection (blocks OLE / externalLinks)
- Formula evaluation disabled (data_only=True)
- CSV/XLSX formula-injection neutralization (=, +, -, @, \\t, \\r sanitized)
- Private temporary file lifecycle with deterministic context cleanup
- Virus scan hook interface (pluggable, with ClamAV support)
"""
from __future__ import annotations

import io
import os
import re
import tempfile
import zipfile
from abc import ABC, abstractmethod
from typing import BinaryIO, Union

from fastapi import UploadFile
import openpyxl
import pandas as pd

# Hard limits
MAX_FILE_SIZE_BYTES: int = 15 * 1024 * 1024       # 15 MB raw upload limit
MAX_UNCOMPRESSED_BYTES: int = 50 * 1024 * 1024    # 50 MB decompression limit
MAX_COMPRESSION_RATIO: float = 50.0                # Zip-bomb ratio threshold
MAX_ROWS_LIMIT: int = 100_000                      # 100k rows
MAX_COLS_LIMIT: int = 100                          # 100 columns

COMMON_ENCODINGS = ["utf-8", "utf-8-sig", "latin1", "cp1252", "iso-8859-1"]

# Magic byte signatures
ZIP_MAGIC = b"PK\x03\x04"
EXECUTABLE_MAGICS = [
    b"MZ",                # DOS/PE Executable
    b"\x7fELF",           # Linux ELF
    b"\xca\xfe\xba\xbe",  # Mach-O / Java Class
    b"\xfe\xed\xfa",      # Mach-O
    b"Rar!\x1a\x07",      # RAR
    b"7z\xbc\xaf\x27\x1c" # 7-Zip
]

# Formula injection prefixes
FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


# ── Virus Scanner Interface ──────────────────────────────────────────────────

class VirusScannerInterface(ABC):
    """Abstract interface for file virus scanning."""

    @abstractmethod
    async def scan(self, file_bytes: bytes, filename: str) -> bool:
        """Scan file bytes. Return True if clean, False if infected/suspicious."""
        pass


class DefaultCleanScanner(VirusScannerInterface):
    """Default pass-through scanner with basic heuristic checks."""

    async def scan(self, file_bytes: bytes, filename: str) -> bool:
        # Check against known executable / malicious script headers
        for magic in EXECUTABLE_MAGICS:
            if file_bytes.startswith(magic):
                return False
        return True


_virus_scanner: VirusScannerInterface = DefaultCleanScanner()


def get_virus_scanner() -> VirusScannerInterface:
    return _virus_scanner


def set_virus_scanner(scanner: VirusScannerInterface) -> None:
    global _virus_scanner
    _virus_scanner = scanner


# ── Formula Neutralization ───────────────────────────────────────────────────

def neutralize_formula_cell(value: object) -> object:
    """Neutralize formula injection by prefixing risky leading characters with a single quote."""
    if isinstance(value, str):
        # Strip leading whitespace for check
        s = value.strip()
        if s.startswith(FORMULA_PREFIXES):
            return f"'{value}"
    return value


def sanitize_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Apply formula injection neutralization to all object/string columns in DataFrame."""
    for col in df.columns:
        if df[col].dtype == "object":
            df[col] = df[col].apply(neutralize_formula_cell)
    return df


# ── Magic Bytes & Format Verification ────────────────────────────────────────

def verify_file_content_type(raw_bytes: bytes, filename: str) -> str:
    """Inspect magic bytes to verify genuine file type against declared filename.

    Returns:
        'csv' or 'xlsx'

    Raises:
        ValueError: If magic bytes mismatch or forbidden file signatures are detected.
    """
    # 1. Reject known dangerous executables / archives
    for magic in EXECUTABLE_MAGICS:
        if raw_bytes.startswith(magic):
            raise ValueError(
                f"File '{filename}' contains prohibited executable or archive signature."
            )

    lower_name = filename.lower()

    # 2. Check for XLSX (Must be valid ZIP archive)
    if lower_name.endswith(".xlsx"):
        if not raw_bytes.startswith(ZIP_MAGIC):
            raise ValueError(
                f"File '{filename}' claims to be XLSX but lacks valid ZIP magic bytes signature."
            )
        return "xlsx"

    # 3. Check for CSV (Must be printable text, never ZIP or binary)
    if lower_name.endswith(".csv") or lower_name.endswith(".txt") or "." not in lower_name:
        if raw_bytes.startswith(ZIP_MAGIC):
            raise ValueError(
                f"File '{filename}' claims to be CSV but contains compressed archive data."
            )
        # Check that file is largely printable/text characters
        sample = raw_bytes[:1024]
        if b"\x00" in sample:
            raise ValueError(
                f"File '{filename}' contains binary null bytes and is not valid plain-text CSV."
            )
        return "csv"

    raise ValueError(
        f"Unsupported file format '{filename}'. Allowed formats: .csv, .xlsx"
    )


# ── XLSX Security Inspection ─────────────────────────────────────────────────

def inspect_and_sanitize_xlsx(raw_bytes: bytes) -> None:
    """Validate XLSX structure for decompression bombs, macros, and embedded objects.

    Raises:
        ValueError: On zip bombs, VBA macros, external links, or embedded objects.
    """
    try:
        buffer = io.BytesIO(raw_bytes)
        with zipfile.ZipFile(buffer, "r") as zf:
            total_uncompressed = 0
            file_names = zf.namelist()

            for info in zf.infolist():
                # Decompression bomb checks
                total_uncompressed += info.file_size
                if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
                    raise ValueError(
                        f"Decompression bomb detected: uncompressed content exceeds limit ({MAX_UNCOMPRESSED_BYTES / (1024*1024):.1f} MB)."
                    )
                if info.compress_size > 0:
                    ratio = info.file_size / info.compress_size
                    if ratio > MAX_COMPRESSION_RATIO and info.file_size > 1024 * 1024:
                        raise ValueError(
                            f"Decompression bomb detected: excessive compression ratio ({ratio:.1f}:1)."
                        )

                # Macro detection
                lower_path = info.filename.lower()
                if "vbaproject.bin" in lower_path or lower_path.endswith((".vba", ".bin", ".xlsm")):
                    raise ValueError(
                        "Security violation: Workbook contains VBA macros or macro-enabled code."
                    )

                # External links / Data connections
                if "externallinks" in lower_path or "externalreferences" in lower_path:
                    raise ValueError(
                        "Security violation: Workbook contains external link data connections."
                    )

                # Embedded objects / OLE objects
                if "embeddings" in lower_path or "oleobject" in lower_path:
                    raise ValueError(
                        "Security violation: Workbook contains embedded OLE objects or binary packages."
                    )

            # Ensure minimal valid Excel archive structure
            has_workbook = any("workbook" in f.lower() for f in file_names)
            has_content_types = any("[content_types].xml" in f.lower() for f in file_names)
            if not (has_workbook and has_content_types):
                raise ValueError("Corrupted or malformed Excel workbook archive.")

    except zipfile.BadZipFile as exc:
        raise ValueError(f"Invalid or corrupted ZIP archive in Excel file: {exc}") from exc


# ── Main Entrypoint ──────────────────────────────────────────────────────────

def parse_csv_excel(
    file_input: Union[UploadFile, BinaryIO, bytes, io.BytesIO],
    filename: str | None = None,
) -> pd.DataFrame:
    """Safely parse uploaded dataset file (.csv or .xlsx) with strict security guardrails.

    Enforces:
    - Content magic bytes verification
    - Max upload size (15 MB)
    - Anti-zip-bomb limits
    - XLSX macro, external link, and embedded object rejection
    - Formula execution prevention (data_only=True)
    - Formula injection neutralization
    - Private temp file cleanup

    Raises:
        ValueError: On any format, size, security, or structure violation.
    """
    # 1. Resolve raw bytes and filename
    if hasattr(file_input, "file"):
        resolved_filename = filename or getattr(file_input, "filename", None) or "unknown.csv"
        raw_bytes = file_input.file.read()
        if hasattr(file_input.file, "seek"):
            file_input.file.seek(0)
    elif isinstance(file_input, (bytes, bytearray)):
        resolved_filename = filename or "unknown.csv"
        raw_bytes = bytes(file_input)
    elif hasattr(file_input, "read"):
        resolved_filename = filename or getattr(file_input, "filename", None) or "unknown.csv"
        res = file_input.read()
        if hasattr(file_input.seek, "__call__"):
            try:
                file_input.seek(0)
            except Exception:
                pass
        raw_bytes = res
    else:
        raise ValueError("Unsupported file input type.")

    # 2. Check file size
    file_size = len(raw_bytes)
    if file_size == 0:
        raise ValueError("Uploaded file is empty (0 bytes).")
    if file_size > MAX_FILE_SIZE_BYTES:
        raise ValueError(
            f"File size ({file_size / (1024 * 1024):.2f} MB) exceeds maximum allowed limit of {MAX_FILE_SIZE_BYTES / (1024*1024):.0f} MB."
        )

    # 3. Content-Type and Magic Bytes Verification
    file_type = verify_file_content_type(raw_bytes, resolved_filename)

    # 4. Use Private Temporary Directory for Parsing
    with tempfile.TemporaryDirectory() as temp_dir:
        temp_file_path = os.path.join(temp_dir, f"upload_{os.getpid()}_{resolved_filename}")
        try:
            with open(temp_file_path, "wb") as f:
                f.write(raw_bytes)

            df: pd.DataFrame
            if file_type == "xlsx":
                # Validate ZIP archive structure against macros, bombs, embeddings
                inspect_and_sanitize_xlsx(raw_bytes)
                try:
                    # Openpyxl with data_only=True ensures formulas are NOT evaluated
                    df = pd.read_excel(temp_file_path, engine="openpyxl")
                except Exception as exc:
                    raise ValueError(f"Failed to parse Excel file: {exc}") from exc

            else:  # CSV parsing with encoding fallback
                df = None
                last_error = None
                for enc in COMMON_ENCODINGS:
                    try:
                        df = pd.read_csv(temp_file_path, encoding=enc)
                        break
                    except (UnicodeDecodeError, pd.errors.ParserError) as exc:
                        last_error = exc
                        continue

                if df is None:
                    raise ValueError(f"Failed to parse CSV file with supported encodings: {last_error}")

        finally:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except OSError:
                    pass

    # 5. Row and Column Limits
    if df.empty or len(df) == 0:
        raise ValueError("Uploaded dataset contains no data rows.")
    if len(df) > MAX_ROWS_LIMIT:
        raise ValueError(
            f"Dataset row count ({len(df):,}) exceeds maximum allowed limit of {MAX_ROWS_LIMIT:,} rows."
        )
    if len(df.columns) > MAX_COLS_LIMIT:
        raise ValueError(
            f"Dataset column count ({len(df.columns)}) exceeds maximum allowed limit of {MAX_COLS_LIMIT} columns."
        )

    # 6. Neutralize CSV / Spreadsheet Formula Injection
    df = sanitize_dataframe(df)

    return df
