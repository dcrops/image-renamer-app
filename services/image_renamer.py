import io
import os
import zipfile
from dataclasses import dataclass
from typing import Dict, List, Tuple

from PIL import Image
from google import genai

from utils.filenames import sanitize_slug, unique_name

SUPPORTED_EXTS = (".png", ".jpg", ".jpeg", ".webp")


@dataclass
class RenameResult:
    original_path: str   # path inside zip
    new_path: str        # path inside output zip
    status: str          # ok / skipped / error
    error: str = ""


class ImageRenamerService:
    def __init__(self, api_key: str, model: str):
        self.client = genai.Client(api_key=api_key)
        self.model = model

    def _suggest_base_name(self, prompt: str, img: Image.Image) -> str:
        resp = self.client.models.generate_content(
            model=self.model,
            contents=[prompt, img],
        )
        text = getattr(resp, "text", "") or ""
        return sanitize_slug(text)

    def rename_zip_bytes(
        self,
        input_zip_bytes: bytes,
        prompt: str,
        dry_run: bool = False,
        output_root_folder: str = "renamed",
    ) -> Tuple[bytes, List[RenameResult]]:
        used_names: Dict[str, int] = {}  # de-dupe by filename across entire archive
        results: List[RenameResult] = []

        in_buf = io.BytesIO(input_zip_bytes)
        out_buf = io.BytesIO()

        with zipfile.ZipFile(in_buf, "r") as zin, zipfile.ZipFile(
            out_buf, "w", compression=zipfile.ZIP_DEFLATED
        ) as zout:

            # Iterate files (skip directories)
            for info in zin.infolist():
                if info.is_dir():
                    continue

                original_path = info.filename
                _, ext = os.path.splitext(original_path)
                ext = ext.lower()

                if ext not in SUPPORTED_EXTS:
                    results.append(RenameResult(original_path, "", "skipped", "Unsupported file type"))
                    continue

                try:
                    data = zin.read(info)

                    img = Image.open(io.BytesIO(data))
                    base = self._suggest_base_name(prompt, img)
                    new_filename = unique_name(base, ext, used_names)

                    # preserve subfolder structure
                    folder = os.path.dirname(original_path).replace("\\", "/")
                    if folder:
                        new_path = f"{output_root_folder}/{folder}/{new_filename}"
                    else:
                        new_path = f"{output_root_folder}/{new_filename}"

                    results.append(RenameResult(original_path, new_path, "ok"))

                    if not dry_run:
                        zout.writestr(new_path, data)

                except Exception as e:
                    results.append(RenameResult(original_path, "", "error", str(e)))

        return out_buf.getvalue(), results
