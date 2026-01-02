from dotenv import load_dotenv
load_dotenv()
import os
import streamlit as st

from services.image_renamer import ImageRenamerService

DEFAULT_PROMPT = """
Analyze this image in detail.
Generate a descriptive image filename using only these rules:
- Relevant keywords describing the image, separated by underscores.
- Lowercase letters only.
- No special characters.
Respond ONLY with the image filename (no extension).

Example: child_running_in_the_rain
""".strip()

st.set_page_config(page_title="AI Image Renamer (ZIP)", layout="wide")
st.title("📦🖼️ AI Image Renamer (ZIP-in → ZIP-out)")
st.write("Upload a ZIP of images (folders supported). Download a ZIP with renamed files (same folder structure).")

api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.warning("Missing environment variable: GOOGLE_API_KEY (set this in Render).", icon="⚠️")
    st.stop()

colA, colB = st.columns([1, 1])
with colA:
    model = st.selectbox("Model", ["gemini-2.0-flash", "gemini-2.5-flash"], index=0)
with colB:
    dry_run = st.toggle("Dry run (preview names only)", value=False)

out_root = "renamed"

prompt = st.text_area("Prompt", value=DEFAULT_PROMPT, height=180)

zip_file = st.file_uploader("Upload ZIP of images", type=["zip"])

st.caption("ℹ️ Output files are always written under a 'renamed/' folder to protect originals.")

@st.cache_resource
def get_service(api_key: str, model: str) -> ImageRenamerService:
    return ImageRenamerService(api_key=api_key, model=model)

service = get_service(api_key, model)

go = st.button("Rename ZIP", type="primary", disabled=zip_file is None)

if go and zip_file is not None:
    with st.spinner("Processing ZIP with Gemini..."):
        input_zip_bytes = zip_file.read()
        out_zip_bytes, results = service.rename_zip_bytes(
            input_zip_bytes=input_zip_bytes,
            prompt=prompt,
            dry_run=dry_run,
            output_root_folder=out_root.strip().strip("/").strip() or "renamed",
        )

    st.subheader("Results")
    ok = sum(r.status == "ok" for r in results)
    err = sum(r.status == "error" for r in results)
    skip = sum(r.status == "skipped" for r in results)
    st.write(f"✅ {ok} renamed  |  ⚠️ {skip} skipped  |  ❌ {err} errors")

    # Show a compact preview list
    for r in results[:200]:
        if r.status == "ok":
            st.success(f"{r.original_path} → {r.new_path}")
        elif r.status == "skipped":
            st.info(f"{r.original_path} (skipped: {r.error})")
        else:
            st.error(f"{r.original_path} (error: {r.error})")

    if len(results) > 200:
        st.caption(f"Showing first 200 of {len(results)} entries.")

    if not dry_run:
        st.download_button(
            "Download renamed ZIP",
            data=out_zip_bytes,
            file_name="renamed_images.zip",
            mime="application/zip",
        )
