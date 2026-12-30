"""Desktop interface for combining and renaming photos."""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

from engine import (
    plan_combine,
    plan_rename,
    destination_path,
    copy_photos
)


class App(tk.Tk):

    def __init__(self):
        super().__init__()

        self.title("Photo Organizer")
        self.geometry("780x620")
        self.minsize(700, 520)

        self.combine_folders = []
        self.combine_items = None
        self.combine_destination = None

        self.rename_items = None
        self.rename_destination = None

        self.collection_name = tk.StringVar(value="All Images")
        self.combine_prefix = tk.StringVar(value="PIC")

        self.rename_folder = tk.StringVar(value="")
        self.rename_prefix = tk.StringVar(value="IMG")

        # Style the main tabs.
        style = ttk.Style(self)

        style.configure(
            "Photo.TNotebook.Tab",
            font=("Segoe UI", 11, "bold"),
            padding=(22, 12)
        )

        style.configure(
            "Photo.TNotebook",
            tabmargins=(5, 5, 5, 0)
        )

        self.tabs = ttk.Notebook(
            self,
            style="Photo.TNotebook"
        )
        self.tabs.pack(fill="both", expand=True)

        self.combine_tab = ttk.Frame(self.tabs)
        self.rename_tab = ttk.Frame(self.tabs)

        self.tabs.add(self.combine_tab, text="Combine Photos")
        self.tabs.add(self.rename_tab, text="Rename Files")

        self.build_combine_tab()
        self.build_rename_tab()

    # Shared controls

    def choose_folder(self, variable):
        folder = filedialog.askdirectory()

        if folder:
            variable.set(folder)

    def clear_tree(self, tree):
        for row in tree.get_children():
            tree.delete(row)

    def invalidate_combine(self):
        self.combine_items = None
        self.combine_destination = None

    def invalidate_rename(self):
        self.rename_items = None
        self.rename_destination = None

    # Combine Photos

    def build_combine_tab(self):

        frame = ttk.Frame(self.combine_tab, padding=20)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="Combine Photos",
            font=("Segoe UI", 18, "bold"),
            fg="#17365D"
        ).pack(anchor="w")

        tk.Label(
            frame,
            text="Sort and combine photos by capture time.",
            font=("Segoe UI", 10),
            fg="#666666"
        ).pack(anchor="w", pady=(5, 5))

        tk.Label(
            frame,
            text="Make sure your camera clocks are synchronized.",
            font=("Segoe UI", 10),
            fg="#0000FF"
        ).pack(anchor="w", pady=(0, 18))

        ttk.Label(
            frame,
            text="Source folders",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        self.camera_frame = ttk.Frame(frame)
        self.camera_frame.pack(fill="x", pady=8)

        self.add_camera()
        self.add_camera()

        ttk.Button(
            frame,
            text="+ Add another source",
            command=self.add_camera
        ).pack(anchor="w", pady=(0, 15))

        ttk.Label(
            frame,
            text="Output settings",
            font=("Segoe UI", 11, "bold")
        ).pack(anchor="w")

        settings = ttk.Frame(frame)
        settings.pack(fill="x", pady=10)

        ttk.Label(
            settings,
            text="Collection name (optional)"
        ).pack(side="left")

        ttk.Entry(
            settings,
            textvariable=self.collection_name,
            width=20
        ).pack(side="left", padx=(10, 20))

        ttk.Label(
            settings,
            text="Photo prefix (optional)"
        ).pack(side="left")

        ttk.Entry(
            settings,
            textvariable=self.combine_prefix,
            width=8
        ).pack(side="left", padx=10)

        buttons = ttk.Frame(frame)
        buttons.pack(pady=15)

        ttk.Button(
            buttons,
            text="Preview",
            command=self.preview_combine
        ).pack(side="left", padx=6)

        ttk.Button(
            buttons,
            text="Combine Photos",
            command=self.execute_combine
        ).pack(side="left", padx=6)

        self.combine_tree = ttk.Treeview(
            frame,
            columns=("time", "original", "new"),
            show="headings"
        )

        for column, heading, width in [
            ("time", "Capture time", 150),
            ("original", "Original filename", 300),
            ("new", "New filename", 180)
        ]:
            self.combine_tree.heading(column, text=heading)
            self.combine_tree.column(column, width=width)

        self.combine_tree.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.combine_status = tk.StringVar(value="")

        ttk.Label(
            frame,
            textvariable=self.combine_status
        ).pack(anchor="w")

        for variable in (
            self.collection_name,
            self.combine_prefix
        ):
            variable.trace_add(
                "write",
                lambda *_: self.invalidate_combine()
            )

    def add_camera(self):

        folder_var = tk.StringVar()

        row = ttk.Frame(self.camera_frame)
        row.pack(fill="x", pady=4)

        label = ttk.Label(
            row,
            text=f"Source {len(self.combine_folders) + 1}",
            width=10
        )
        label.pack(side="left")

        ttk.Entry(
            row,
            textvariable=folder_var
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=6
        )

        ttk.Button(
            row,
            text="Choose folder",
            command=lambda: self.choose_folder(folder_var)
        ).pack(side="left")

        camera = {
            "variable": folder_var,
            "row": row,
            "label": label
        }

        ttk.Button(
            row,
            text="Remove",
            command=lambda: self.remove_camera(camera)
        ).pack(side="left", padx=6)

        self.combine_folders.append(camera)

        folder_var.trace_add(
            "write",
            lambda *_: self.invalidate_combine()
        )

        self.invalidate_combine()

    def remove_camera(self, camera):

        camera["row"].destroy()
        self.combine_folders.remove(camera)

        for number, item in enumerate(
            self.combine_folders,
            start=1
        ):
            item["label"].config(
                text=f"Source {number}"
            )

        self.invalidate_combine()

    def get_combine_folders(self):

        folders = [
            camera["variable"].get().strip()
            for camera in self.combine_folders
            if camera["variable"].get().strip()
        ]

        if not folders:
            raise ValueError("Select at least one source folder.")

        return folders

    def preview_combine(self):

        self.clear_tree(self.combine_tree)
        self.invalidate_combine()

        try:
            folders = self.get_combine_folders()

            parents = {
                Path(folder).resolve().parent
                for folder in folders
            }

            if len(parents) != 1:
                raise ValueError(
                    "All source folders must have the same parent folder."
                )

            parent = parents.pop()

            folder_name = (
                self.collection_name.get().strip()
                or "All Images"
            )

            destination = destination_path(
                parent,
                folder_name,
                folders
            )

            items, warnings = plan_combine(
                folders,
                self.combine_prefix.get().strip() or "PIC"
            )

            if not items:
                raise ValueError(
                    "No photos with valid capture times were found."
                )

            self.combine_items = items
            self.combine_destination = destination

            for item in items:
                self.combine_tree.insert(
                    "",
                    "end",
                    values=(
                        item.capture_time.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        item.source.name,
                        item.target_name
                    )
                )

            self.combine_status.set(
                f"{len(items)} files ready. Output: {destination}"
            )

            if warnings:
                messagebox.showwarning(
                    "Some photos were skipped",
                    "\n".join(warnings[:12])
                )

        except Exception as error:
            messagebox.showerror(
                "Preview error",
                str(error)
            )

    def execute_combine(self):

        if self.combine_items is None:
            self.preview_combine()

            if self.combine_items is None:
                return

        confirmed = messagebox.askyesno(
            "Combine Photos",
            f"Copy {len(self.combine_items)} files into:\n\n"
            f"{self.combine_destination}\n\n"
            "Original files will not be changed."
        )

        if not confirmed:
            return

        try:
            copy_photos(
                self.combine_items,
                self.combine_destination
            )

            self.combine_status.set(
                "Photos combined successfully."
            )

            self.invalidate_combine()

            messagebox.showinfo(
                "Complete",
                "Photos combined successfully."
            )

        except Exception as error:
            messagebox.showerror("Error", str(error))

    # Rename Files

    def build_rename_tab(self):

        frame = ttk.Frame(self.rename_tab, padding=20)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="Rename Files",
            font=("Segoe UI", 18, "bold"),
            fg="#17365D"
        ).pack(anchor="w")

        tk.Label(
            frame,
            text="Rename photos while keeping matching RAW and JPEG files together.",
            font=("Segoe UI", 10),
            fg="#666666"
        ).pack(anchor="w", pady=(5, 20))

        ttk.Label(
            frame,
            text="Source folder"
        ).pack(anchor="w")

        folder_row = ttk.Frame(frame)
        folder_row.pack(fill="x", pady=8)

        ttk.Entry(
            folder_row,
            textvariable=self.rename_folder
        ).pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 10)
        )

        ttk.Button(
            folder_row,
            text="Choose folder",
            command=lambda: self.choose_folder(
                self.rename_folder
            )
        ).pack(side="left")

        ttk.Label(
            frame,
            text="Photo prefix (optional)"
        ).pack(anchor="w", pady=(15, 5))

        ttk.Entry(
            frame,
            textvariable=self.rename_prefix,
            width=15
        ).pack(anchor="w")

        tk.Label(
            frame,
            text="Example: IMG001.JPG",
            font=("Segoe UI", 9),
            fg="#666666"
        ).pack(anchor="w", pady=(5, 20))

        buttons = ttk.Frame(frame)
        buttons.pack(pady=10)

        ttk.Button(
            buttons,
            text="Preview",
            command=self.preview_rename
        ).pack(side="left", padx=6)

        ttk.Button(
            buttons,
            text="Rename Files",
            command=self.execute_rename
        ).pack(side="left", padx=6)

        self.rename_tree = ttk.Treeview(
            frame,
            columns=("original", "new"),
            show="headings"
        )

        self.rename_tree.heading(
            "original",
            text="Original filename"
        )

        self.rename_tree.heading(
            "new",
            text="New filename"
        )

        self.rename_tree.column("original", width=350)
        self.rename_tree.column("new", width=250)

        self.rename_tree.pack(
            fill="both",
            expand=True,
            pady=10
        )

        self.rename_status = tk.StringVar(value="")

        ttk.Label(
            frame,
            textvariable=self.rename_status
        ).pack(anchor="w")

        self.rename_folder.trace_add(
            "write",
            lambda *_: self.invalidate_rename()
        )

        self.rename_prefix.trace_add(
            "write",
            lambda *_: self.invalidate_rename()
        )

    def preview_rename(self):

        self.clear_tree(self.rename_tree)
        self.invalidate_rename()

        try:
            folder = Path(
                self.rename_folder.get()
            ).resolve()

            items = plan_rename(
                folder,
                self.rename_prefix.get().strip() or "IMG"
            )

            destination = destination_path(
                folder.parent,
                "Renamed Files",
                [folder]
            )

            self.rename_items = items
            self.rename_destination = destination

            for item in items:
                self.rename_tree.insert(
                    "",
                    "end",
                    values=(
                        item.source.name,
                        item.target_name
                    )
                )

            self.rename_status.set(
                f"{len(items)} files ready. Output: {destination}"
            )

        except Exception as error:
            messagebox.showerror(
                "Preview error",
                str(error)
            )

    def execute_rename(self):

        if self.rename_items is None:
            self.preview_rename()

            if self.rename_items is None:
                return

        confirmed = messagebox.askyesno(
            "Rename Files",
            f"Copy {len(self.rename_items)} files into:\n\n"
            f"{self.rename_destination}\n\n"
            "Original files will not be changed."
        )

        if not confirmed:
            return

        try:
            copy_photos(
                self.rename_items,
                self.rename_destination
            )

            self.rename_status.set(
                "Files renamed successfully."
            )

            self.invalidate_rename()

            messagebox.showinfo(
                "Complete",
                "Files renamed successfully."
            )

        except Exception as error:
            messagebox.showerror("Error", str(error))


if __name__ == "__main__":
    App().mainloop()