"""Handles photo sorting, file pairing, and renaming."""

from pathlib import Path
from dataclasses import dataclass
from datetime import datetime
from PIL import Image

import csv
import re
import shutil


JPEG_EXT = {".jpg", ".jpeg"}

RAW_EXT = {
    ".nef", ".nrw", ".cr2", ".cr3",
    ".arw", ".raf", ".rw2", ".orf",
    ".dng", ".pef", ".srw", ".3fr", ".iiq"
}

SUPPORTED_EXT = JPEG_EXT | RAW_EXT


@dataclass(frozen=True)
class Item:
    source: Path
    target_name: str
    capture_time: datetime | None = None


def validate_prefix(prefix):
    """Check the filename prefix."""

    if not re.fullmatch(r"[A-Za-z0-9_-]{1,30}", prefix):
        raise ValueError(
            "Use 1-30 letters, numbers, underscores or hyphens."
        )


def capture_time(jpg):
    """Read the capture time from JPEG metadata."""

    try:
        with Image.open(jpg) as image:
            exif = image.getexif()
            details = exif.get_ifd(34665)

            value = (
                details.get(36867)
                or details.get(36868)
                or exif.get(36867)
                or exif.get(36868)
                or exif.get(306)
            )

            if value:
                return datetime.strptime(
                    str(value)[:19],
                    "%Y:%m:%d %H:%M:%S"
                )

    except (OSError, ValueError, TypeError, OverflowError):
        pass

    return None


def get_photos(folder):
    """List supported photos in a folder."""

    folder = Path(folder).resolve()

    if not folder.is_dir():
        raise ValueError(f"Folder not found: {folder}")

    return sorted(
        [
            file
            for file in folder.iterdir()
            if file.is_file()
            and file.suffix.lower() in SUPPORTED_EXT
        ],
        key=lambda file: file.name.casefold()
    )


def group_photos(files):
    """Group files with matching names before the extension."""

    groups = {}

    for file in files:
        groups.setdefault(file.stem.casefold(), []).append(file)

    return groups


def validate_unique_targets(items):
    """Check for duplicate output filenames."""

    names = [item.target_name.casefold() for item in items]

    if len(names) != len(set(names)):
        raise ValueError(
            "Duplicate output filenames detected."
        )


def plan_combine(folders, prefix="PIC"):
    """Sort photos from multiple folders by capture time."""

    validate_prefix(prefix)

    folders = [Path(folder).resolve() for folder in folders]

    if not folders:
        raise ValueError("Select at least one source folder.")

    if len(folders) != len(set(folders)):
        raise ValueError("The same folder was selected twice.")

    groups = []
    warnings = []

    for folder in folders:
        photos = get_photos(folder)

        for stem, members in group_photos(photos).items():

            jpgs = [
                file for file in members
                if file.suffix.lower() in JPEG_EXT
            ]

            raws = [
                file for file in members
                if file.suffix.lower() in RAW_EXT
            ]

            if len(jpgs) != 1 or len(raws) > 1:
                warnings.append(
                    f"Skipped RAW-only or ambiguous files: "
                    f"{folder.name}/{stem}"
                )
                continue

            timestamp = capture_time(jpgs[0])

            if timestamp is None:
                warnings.append(
                    f"Missing capture time: {jpgs[0].name}"
                )
                continue

            groups.append(
                (
                    timestamp,
                    str(folder).casefold(),
                    stem,
                    [jpgs[0]] + raws
                )
            )

    groups.sort(key=lambda group: group[:3])

    items = []

    for number, (timestamp, _, _, members) in enumerate(
        groups, start=1
    ):
        for file in members:
            items.append(
                Item(
                    source=file,
                    target_name=(
                        f"{prefix}_{number:06d}"
                        f"{file.suffix.lower()}"
                    ),
                    capture_time=timestamp
                )
            )

    validate_unique_targets(items)

    return items, warnings


def plan_rename(folder, prefix="IMG"):
    """Assign sequential filenames to photos in one folder."""

    validate_prefix(prefix)

    photos = get_photos(folder)
    groups = group_photos(photos)

    if not groups:
        raise ValueError("No supported photos found.")

    items = []

    for number, (_, members) in enumerate(
        sorted(groups.items()), start=1
    ):
        for file in members:
            items.append(
                Item(
                    source=file,
                    target_name=(
                        f"{prefix}{number:03d}{file.suffix}"
                    )
                )
            )

    validate_unique_targets(items)

    return items


def destination_path(base, name, source_folders):
    """Check the destination folder before copying."""

    if (
        not name
        or name.strip() != name
        or name in (".", "..")
        or re.search(r'[<>:"/\\|?*\x00-\x1f]', name)
        or name.endswith(".")
        or name.endswith(" ")
    ):
        raise ValueError("Enter a valid folder name.")

    reserved = {
        "CON", "PRN", "AUX", "NUL",
        *(f"COM{i}" for i in range(1, 10)),
        *(f"LPT{i}" for i in range(1, 10))
    }

    if name.split(".")[0].upper() in reserved:
        raise ValueError("This folder name is reserved by Windows.")

    base = Path(base).resolve()

    if not base.is_dir():
        raise ValueError("The parent folder does not exist.")

    destination = base / name

    for source in source_folders:
        source = Path(source).resolve()

        if (
            destination == source
            or destination in source.parents
            or source in destination.parents
        ):
            raise ValueError(
                "The output folder must be outside the source folders."
            )

    if destination.exists():
        raise FileExistsError(
            f"The folder '{name}' already exists."
        )

    return destination


def copy_photos(items, destination):
    """Copy photos without changing the original files."""

    if not items:
        raise ValueError("No photos to copy.")

    destination = Path(destination)
    destination.mkdir(exist_ok=False)

    try:
        for item in items:
            target = destination / item.target_name

            with item.source.open("rb") as source:
                with target.open("xb") as output:
                    shutil.copyfileobj(
                        source,
                        output,
                        length=1024 * 1024
                    )

            shutil.copystat(item.source, target)

        # Save a record of the original and new filenames.
        manifest = destination / "photo_manifest.csv"

        with manifest.open(
            "x",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            writer = csv.writer(file)

            writer.writerow([
                "Original file",
                "New filename",
                "Capture time"
            ])

            for item in items:
                writer.writerow([
                    str(item.source),
                    item.target_name,
                    (
                        item.capture_time.isoformat(" ")
                        if item.capture_time else ""
                    )
                ])

    except Exception:
        # Remove incomplete output if copying fails.
        shutil.rmtree(destination)
        raise
