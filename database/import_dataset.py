
import hashlib
import io
import re
import zipfile
import uuid
import os
import streamlit as st

from database.client import get_supabase


def extract_filename_info(filename):
    # Remove folder path and file extension
    filename = os.path.splitext(os.path.basename(filename))[0]

    # Extract CVM stage
    match = re.match(r"^S([1-6])_(.+)$", filename, re.IGNORECASE)

    if not match:
        return None

    stage_number = match.group(1)
    patient_name = match.group(2)

    # Remove date and time, including optional numeric suffix
    # Examples:
    # _27032017_105126
    # _27032017_105126_1
    # _27032017_105126_(1)
    patient_name = re.sub(
        r"_\d{8}_\d{6}(?:_\d+|_\(\d+\))?$",
        "",
        patient_name
    )

    # Remove duplicate suffix such as _(1)
    patient_name = re.sub(
        r"_\(\d+\)$",
        "",
        patient_name
    )

    # Convert underscores into spaces
    patient_name = patient_name.replace("_", " ").strip()

    if not patient_name:
        return None

    # Return dictionary to match import_dataset()
    return {
        "patient_name": patient_name,
        "actual_stage": f"CS{stage_number}"
    }

def calculate_hash(image_bytes):
    return hashlib.sha256(image_bytes).hexdigest()


def import_dataset(zip_file):
    supabase = get_supabase()

    uploaded_by = st.session_state.auth_user["user_id"]

    results = {
        "successful": 0,
        "skipped": 0,
        "failed": 0,
        "errors": []
    }

    # Cache patient IDs to avoid repeated lookups
    patient_cache = {}

    with zipfile.ZipFile(zip_file) as archive:

        image_files = [
            f for f in archive.namelist()
            if not f.endswith("/")
            and f.lower().endswith((".png", ".jpg", ".jpeg"))
        ]

        for file_path in image_files:

            try:
                filename = file_path.rsplit("/", 1)[-1]

                info = extract_filename_info(filename)

                if not info:
                    results["skipped"] += 1
                    results["errors"].append(
                        f"Invalid filename: {filename}"
                    )
                    continue

                patient_name = info["patient_name"]
                actual_stage = info["actual_stage"]

                image_bytes = archive.read(file_path)
                file_hash = calculate_hash(image_bytes)

                # Check for duplicate image
                duplicate = (
                    supabase.table("radiographs")
                    .select("xray_id")
                    .eq("file_hash", file_hash)
                    .execute()
                )

                if duplicate.data:
                    results["skipped"] += 1
                    continue

                # Find or create patient
                if patient_name not in patient_cache:

                    existing = (
                        supabase.table("patients")
                        .select("patient_id")
                        .eq("patient_name", patient_name)
                        .execute()
                    )

                    if existing.data:
                        patient_id = existing.data[0]["patient_id"]
                    else:
                        new_patient = (
                            supabase.table("patients")
                            .insert({
                                "patient_name": patient_name
                            })
                            .execute()
                        )

                        patient_id = new_patient.data[0]["patient_id"]

                    patient_cache[patient_name] = patient_id

                patient_id = patient_cache[patient_name]

                # Generate unique Storage path
                extension = filename.rsplit(".", 1)[-1].lower()
                storage_path = (
                    f"{patient_id}/{uuid.uuid4()}.{extension}"
                )

                content_type = (
                    "image/png" if extension == "png"
                    else "image/jpeg"
                )

                # Upload image
                supabase.storage.from_(
                    "cvmaxx-radiographs"
                ).upload(
                    storage_path,
                    image_bytes,
                    file_options={
                        "content-type": content_type
                    }
                )

                try:
                    # Insert radiograph record
                    supabase.table("radiographs").insert({
                        "patient_id": patient_id,
                        "actual_stage": actual_stage,
                        "image_path": storage_path,
                        "uploaded_by": uploaded_by,
                        "source_filename": filename,
                        "file_hash": file_hash
                    }).execute()

                    results["successful"] += 1

                except Exception:
                    # Remove uploaded image if DB insertion fails
                    supabase.storage.from_(
                        "cvmaxx-radiographs"
                    ).remove([storage_path])

                    raise

            except Exception as e:
                results["failed"] += 1
                results["errors"].append(
                    f"{file_path}: {str(e)}"
                )

    return results
