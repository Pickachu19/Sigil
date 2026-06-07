import hashlib
import os
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
import tkinter as tk

try:
    import pyzipper
except ImportError:
    pyzipper = None


APP_TITLE = "Sigil"
CHUNK_SIZE = 1024 * 1024


def human_size(size):
    units = ("B", "KB", "MB", "GB", "TB")
    value = float(size)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024


def calculate_hash(file_path, algorithm):
    hash_obj = hashlib.new(algorithm)
    with open(file_path, "rb") as file_obj:
        for chunk in iter(lambda: file_obj.read(CHUNK_SIZE), b""):
            hash_obj.update(chunk)
    return hash_obj.hexdigest()


def iter_files(paths):
    for raw_path in paths:
        path = Path(raw_path)
        if path.is_dir():
            for child in path.rglob("*"):
                if child.is_file():
                    yield child, Path(path.name) / child.relative_to(path)
        elif path.is_file():
            yield path, Path(path.name)


def selected_total_size(paths):
    total = 0
    count = 0
    for file_path, _ in iter_files(paths):
        total += file_path.stat().st_size
        count += 1
    return count, total


def is_strong_password(password):
    has_upper = any(char.isupper() for char in password)
    has_lower = any(char.islower() for char in password)
    has_digit = any(char.isdigit() for char in password)
    has_symbol = any(not char.isalnum() for char in password)
    return len(password) >= 10 and has_upper and has_lower and has_digit and has_symbol


def request_password():
    while True:
        password = simpledialog.askstring("Password", "Enter a strong archive password:", show="*")
        if password is None:
            return None
        if is_strong_password(password):
            return password
        messagebox.showerror(
            "Weak Password",
            "Use at least 10 characters with uppercase, lowercase, number, and symbol.",
        )


def open_location(path):
    folder = Path(path).parent if Path(path).is_file() else Path(path)
    try:
        if sys.platform.startswith("win"):
            os.startfile(folder)
        elif sys.platform == "darwin":
            subprocess.run(["open", str(folder)], check=False)
        else:
            subprocess.run(["xdg-open", str(folder)], check=False)
    except Exception as exc:
        messagebox.showerror("Open Folder", f"Could not open folder:\n{exc}")


def safe_members(zip_obj, destination):
    destination = Path(destination).resolve()
    safe = []
    for member in zip_obj.infolist():
        target = (destination / member.filename).resolve()
        if target != destination and destination not in target.parents:
            raise ValueError(f"Unsafe archive path blocked: {member.filename}")
        safe.append(member)
    return safe


class CompressionApp:
    def __init__(self, root):
        self.root = root
        self.last_output_path = None
        self.root.title(APP_TITLE)
        self.root.geometry("1020x650")
        self.root.minsize(880, 560)

        self.selected_paths = []
        self.password_enabled = tk.BooleanVar(value=False)
        self.include_sha256 = tk.BooleanVar(value=True)
        self.compression_level = tk.IntVar(value=6)
        self.status_text = tk.StringVar(value="Ready")
        self.summary_text = tk.StringVar(value="Select files or a folder to begin.")

        self.configure_style()
        self.build_layout()
        self.write_welcome()

    def configure_style(self):
        self.root.configure(bg="#f5f7fb")
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f5f7fb")
        style.configure("Sidebar.TFrame", background="#172033")
        style.configure("Title.TLabel", background="#172033", foreground="#ffffff", font=("Segoe UI", 19, "bold"))
        style.configure("Sidebar.TLabel", background="#172033", foreground="#b9c4d8", font=("Segoe UI", 10))
        style.configure("TLabel", background="#f5f7fb", foreground="#253044", font=("Segoe UI", 10))
        style.configure("Heading.TLabel", background="#f5f7fb", foreground="#172033", font=("Segoe UI", 16, "bold"))
        style.configure("Card.TFrame", background="#ffffff", relief="flat")
        style.configure("Primary.TButton", font=("Segoe UI", 10, "bold"), padding=(12, 9))
        style.configure("TButton", font=("Segoe UI", 10), padding=(10, 8))
        style.configure("TCheckbutton", background="#f5f7fb", foreground="#253044", font=("Segoe UI", 10))
        style.configure("Horizontal.TScale", background="#f5f7fb")
        style.configure("Status.TLabel", background="#e8edf6", foreground="#35415a", font=("Segoe UI", 9))

    def build_layout(self):
        self.root.columnconfigure(1, weight=1)
        self.root.rowconfigure(0, weight=1)

        sidebar = ttk.Frame(self.root, style="Sidebar.TFrame", padding=(22, 24))
        sidebar.grid(row=0, column=0, sticky="ns")

        ttk.Label(sidebar, text="Sigil", style="Title.TLabel").pack(anchor="w")
        ttk.Label(
            sidebar,
            text="Create, inspect, test, and safely extract ZIP archives.",
            style="Sidebar.TLabel",
            wraplength=210,
        ).pack(anchor="w", pady=(8, 24))

        actions = [
            ("Add Files", self.add_files),
            ("Add Folder", self.add_folder),
            ("Compress Selection", self.compress_selection),
            ("Preview Archive", self.preview_archive),
            ("Test Archive", self.test_archive),
            ("Extract Archive", self.extract_archive),
            ("Clear", self.clear_all),
        ]
        for label, command in actions:
            ttk.Button(sidebar, text=label, command=command, style="Primary.TButton").pack(fill="x", pady=4)

        ttk.Button(sidebar, text="Open Last Output", command=self.open_last_output).pack(fill="x", pady=(22, 4))
        ttk.Button(sidebar, text="Exit", command=self.root.destroy).pack(fill="x", pady=4)

        main = ttk.Frame(self.root, padding=(24, 22))
        main.grid(row=0, column=1, sticky="nsew")
        main.columnconfigure(0, weight=1)
        main.rowconfigure(3, weight=1)

        ttk.Label(main, text="Archive Workspace", style="Heading.TLabel").grid(row=0, column=0, sticky="w")
        ttk.Label(main, textvariable=self.summary_text).grid(row=1, column=0, sticky="w", pady=(4, 16))

        options = ttk.Frame(main)
        options.grid(row=2, column=0, sticky="ew", pady=(0, 12))
        options.columnconfigure(3, weight=1)
        ttk.Checkbutton(options, text="AES password protection", variable=self.password_enabled).grid(row=0, column=0, sticky="w")
        ttk.Checkbutton(options, text="Include SHA-256 details", variable=self.include_sha256).grid(row=0, column=1, sticky="w", padx=(22, 0))
        ttk.Label(options, text="Compression level").grid(row=0, column=2, sticky="e", padx=(22, 8))
        ttk.Scale(options, from_=1, to=9, variable=self.compression_level, orient="horizontal").grid(row=0, column=3, sticky="ew")

        output_card = ttk.Frame(main, style="Card.TFrame", padding=1)
        output_card.grid(row=3, column=0, sticky="nsew")
        output_card.columnconfigure(0, weight=1)
        output_card.rowconfigure(0, weight=1)

        self.output = tk.Text(
            output_card,
            wrap="word",
            bg="#ffffff",
            fg="#253044",
            insertbackground="#253044",
            relief="flat",
            padx=16,
            pady=14,
            font=("Consolas", 10),
        )
        self.output.grid(row=0, column=0, sticky="nsew")
        scrollbar = ttk.Scrollbar(output_card, command=self.output.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.output.configure(yscrollcommand=scrollbar.set)

        status = ttk.Label(self.root, textvariable=self.status_text, style="Status.TLabel", anchor="w", padding=(12, 6))
        status.grid(row=1, column=0, columnspan=2, sticky="ew")

    def write(self, text, clear=False):
        if clear:
            self.output.delete("1.0", tk.END)
        self.output.insert(tk.END, text)
        self.output.see(tk.END)
        self.root.update_idletasks()

    def write_welcome(self):
        self.write(
            "Welcome.\n\n"
            "Use Add Files or Add Folder, then Compress Selection.\n"
            "You can also preview a ZIP before extracting, test archive integrity, and extract with path-traversal protection.\n",
            clear=True,
        )

    def update_selection_summary(self):
        if not self.selected_paths:
            self.summary_text.set("Select files or a folder to begin.")
            return
        count, total = selected_total_size(self.selected_paths)
        self.summary_text.set(f"{count} file(s) selected, total size {human_size(total)}.")

    def add_files(self):
        paths = filedialog.askopenfilenames(title="Select files")
        if not paths:
            return
        self.selected_paths.extend(paths)
        self.show_selected_files()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select a folder")
        if not folder:
            return
        self.selected_paths.append(folder)
        self.show_selected_files()

    def show_selected_files(self):
        self.update_selection_summary()
        self.write("Selected items:\n", clear=True)
        for path in self.selected_paths:
            self.write(f"- {path}\n")

        count, total = selected_total_size(self.selected_paths)
        self.write(f"\nFiles found: {count}\nTotal size: {human_size(total)}\n")
        if self.include_sha256.get():
            self.write("\nSHA-256 fingerprints:\n")
            for file_path, archive_name in iter_files(self.selected_paths):
                self.write(f"- {archive_name}: {calculate_hash(file_path, 'sha256')}\n")
        self.status_text.set("Selection updated")

    def clear_all(self):
        self.selected_paths.clear()
        self.last_output_path = None
        self.update_selection_summary()
        self.status_text.set("Cleared")
        self.write_welcome()

    def archive_name(self):
        return f"sigil_{datetime.now().strftime('%Y%m%d_%H%M%S')}.zip"

    def compress_selection(self):
        if not self.selected_paths:
            messagebox.showwarning("Nothing Selected", "Add files or a folder before compressing.")
            return

        password = None
        if self.password_enabled.get():
            if pyzipper is None:
                messagebox.showerror("Missing Dependency", "Install pyzipper to create AES-encrypted ZIP files.")
                return
            password = request_password()
            if password is None:
                return

        output_path = filedialog.asksaveasfilename(
            title="Save ZIP archive",
            defaultextension=".zip",
            initialfile=self.archive_name(),
            filetypes=[("ZIP archives", "*.zip")],
        )
        if not output_path:
            return

        file_count, original_size = selected_total_size(self.selected_paths)
        self.write("Creating archive...\n", clear=True)
        self.status_text.set("Compressing")

        try:
            if password:
                with pyzipper.AESZipFile(output_path, "w", compression=pyzipper.ZIP_LZMA, encryption=pyzipper.WZ_AES) as zip_obj:
                    zip_obj.setpassword(password.encode("utf-8"))
                    zip_obj.setencryption(pyzipper.WZ_AES, nbits=256)
                    self.write_files_to_archive(zip_obj)
            else:
                level = max(1, min(9, int(self.compression_level.get())))
                with zipfile.ZipFile(output_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=level) as zip_obj:
                    self.write_files_to_archive(zip_obj)

            archive_size = Path(output_path).stat().st_size
            saved = original_size - archive_size
            ratio = (saved / original_size * 100) if original_size else 0
            self.last_output_path = output_path
            self.status_text.set("Archive created")
            self.write(
                "\nArchive created successfully.\n"
                f"Path: {output_path}\n"
                f"Files: {file_count}\n"
                f"Original size: {human_size(original_size)}\n"
                f"Archive size: {human_size(archive_size)}\n"
                f"Space saved: {ratio:.1f}%\n"
            )
            messagebox.showinfo("Success", "Archive created successfully.")
        except Exception as exc:
            self.status_text.set("Compression failed")
            messagebox.showerror("Compression Error", str(exc))

    def write_files_to_archive(self, zip_obj):
        seen_names = set()
        for file_path, archive_name in iter_files(self.selected_paths):
            archive_name = str(archive_name).replace("\\", "/")
            if archive_name in seen_names:
                archive_name = f"{file_path.parent.name}/{archive_name}"
            seen_names.add(archive_name)
            zip_obj.write(file_path, archive_name)
            self.write(f"Added: {archive_name}\n")

    def pick_archive(self):
        return filedialog.askopenfilename(
            title="Select ZIP archive",
            filetypes=[("ZIP archives", "*.zip"), ("All files", "*.*")],
        )

    def preview_archive(self):
        archive_path = self.pick_archive()
        if not archive_path:
            return

        try:
            with zipfile.ZipFile(archive_path) as zip_obj:
                infos = zip_obj.infolist()
                self.write(f"Archive preview: {archive_path}\n\n", clear=True)
                self.write(f"Entries: {len(infos)}\n")
                self.write(f"Archive size: {human_size(Path(archive_path).stat().st_size)}\n\n")
                for info in infos[:250]:
                    encrypted = " encrypted" if info.flag_bits & 0x1 else ""
                    self.write(f"- {info.filename} ({human_size(info.file_size)} -> {human_size(info.compress_size)}{encrypted})\n")
                if len(infos) > 250:
                    self.write(f"\nShowing first 250 of {len(infos)} entries.\n")
                self.status_text.set("Archive preview loaded")
        except Exception as exc:
            self.status_text.set("Preview failed")
            messagebox.showerror("Preview Error", str(exc))

    def test_archive(self):
        archive_path = self.pick_archive()
        if not archive_path:
            return

        password = simpledialog.askstring("Optional Password", "Enter password if needed, otherwise leave blank:", show="*")
        password_bytes = password.encode("utf-8") if password else None
        try:
            archive_cls = pyzipper.AESZipFile if pyzipper else zipfile.ZipFile
            with archive_cls(archive_path) as zip_obj:
                if password_bytes and hasattr(zip_obj, "setpassword"):
                    zip_obj.setpassword(password_bytes)
                bad_file = zip_obj.testzip()
            self.write(f"Integrity test: {archive_path}\n\n", clear=True)
            if bad_file:
                self.write(f"Archive has a problem at: {bad_file}\n")
                self.status_text.set("Archive test failed")
            else:
                self.write("Archive integrity looks good.\n")
                self.status_text.set("Archive test passed")
        except Exception as exc:
            self.status_text.set("Archive test failed")
            messagebox.showerror("Integrity Test Error", str(exc))

    def extract_archive(self):
        archive_path = self.pick_archive()
        if not archive_path:
            return

        destination = filedialog.askdirectory(title="Select extraction folder")
        if not destination:
            return

        password = simpledialog.askstring("Optional Password", "Enter password if needed, otherwise leave blank:", show="*")
        password_bytes = password.encode("utf-8") if password else None

        try:
            archive_cls = pyzipper.AESZipFile if pyzipper else zipfile.ZipFile
            with archive_cls(archive_path) as zip_obj:
                if password_bytes and hasattr(zip_obj, "setpassword"):
                    zip_obj.setpassword(password_bytes)
                members = safe_members(zip_obj, destination)
                zip_obj.extractall(destination, members=members, pwd=password_bytes if not pyzipper else None)

            self.last_output_path = destination
            self.write(
                f"Extracted archive safely.\nArchive: {archive_path}\nDestination: {destination}\n",
                clear=True,
            )
            self.status_text.set("Extraction complete")
            messagebox.showinfo("Success", "Archive extracted successfully.")
        except Exception as exc:
            self.status_text.set("Extraction failed")
            messagebox.showerror("Extraction Error", str(exc))

    def open_last_output(self):
        if not self.last_output_path:
            messagebox.showinfo("Open Last Output", "No output has been created yet.")
            return
        open_location(self.last_output_path)


def main():
    root = tk.Tk()
    app = CompressionApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
