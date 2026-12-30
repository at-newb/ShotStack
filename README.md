# ShotStack
A Windows tool that makes managing photo dumps after a shoot easier.

ShotStack helps photographers organize images from multiple sources while keeping matching RAW and JPEG files together based on time.

## Features

### Combine Photos
- Combine photographs from multiple source folders.
- Sort photographs by capture date and time.
- Keep matching RAW and JPEG files together.
- Rename photographs sequentially.
- Add or remove source folders.
- Customize the output folder name and filename prefix.

### Rename Files
- Rename photographs in a selected folder.
- Use sequential filenames such as IMG001.JPG.
- Customize the filename prefix.
- Keep matching RAW and JPEG files together.

## Supported Formats

JPEG: JPG, JPEG

RAW: NEF, NRW, CR2, CR3, ARW, RAF, RW2,
ORF, DNG, PEF, SRW, 3FR, IIQ

## Download

Download the Windows executable from the Releases section.

No Python installation is required to run the executable.

## How to Use

1. Open PhotoOrganizer.exe.
2. Select Combine Photos or Rename Files.
3. Choose your source folder or folders.
4. Adjust the optional settings if needed.
5. Preview the filenames.
6. Start processing.

The application creates a new output folder.

Original photographs are not modified.

## Important Notes

- Camera clocks must be synchronized for accurate chronological sorting.
- Combine Photos requires JPEG capture timestamps.
- RAW-only files are not currently supported by Combine Photos.
- Files without readable capture timestamps may be skipped.
- The application currently processes files in the selected folder,
  not its subfolders.
- This project is under development. Test with sample photographs.

## Development

Built with Python, Tkinter, and Pillow.

The Windows executable is packaged using PyInstaller.

## License

MIT License.
