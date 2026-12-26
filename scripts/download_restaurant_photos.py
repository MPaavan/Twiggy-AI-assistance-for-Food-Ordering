"""
Download verified restaurant photos for the restaurants in Twiggy Genie dataset.

Setup:
  py -3.12 -m pip install requests
  Set your Google Places API key:
    PowerShell: $env:GOOGLE_MAPS_API_KEY="YOUR_API_KEY"
  Run:
    py -3.12 download_restaurant_photos.py --zip twiggy_genie_v1(1).zip

Google Places API (New) must be enabled and billing configured for the API key.
The script deliberately skips uncertain matches. Synthetic dataset names may not
exist as real businesses; skipped restaurants are listed in unmatched_restaurants.csv.
"""

import argparse
import csv
import io
import json
import os
import re
import time
import zipfile
from pathlib import Path
from difflib import SequenceMatcher

import requests

TEXT_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
PHOTO_URL = "https://places.googleapis.com/v1/{photo_name}/media"

def normalize(value):
    value = (value or "").lower()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    return " ".join(value.split())

def name_similarity(a, b):
    a, b = normalize(a), normalize(b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()

def load_restaurants(zip_path):
    with zipfile.ZipFile(zip_path) as archive:
        csv_name = next(
            n for n in archive.namelist()
            if n.lower().endswith("restaurants.csv")
        )
        content = archive.read(csv_name).decode("utf-8-sig")
    return list(csv.DictReader(io.StringIO(content)))

def search_place(session, api_key, restaurant):
    query = f'{restaurant["name"]}, {restaurant["city"]}, India'
    body = {
        "textQuery": query,
        "maxResultCount": 5,
        "languageCode": "en",
        "regionCode": "IN",
        "locationBias": {
            "circle": {
                "center": {
                    "latitude": float(restaurant["lat"]),
                    "longitude": float(restaurant["lng"]),
                },
                "radius": 15000.0,
            }
        },
    }
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": (
            "places.id,places.displayName,places.formattedAddress,"
            "places.location,places.photos"
        ),
    }
    response = session.post(
        TEXT_SEARCH_URL, headers=headers, json=body, timeout=30
    )
    response.raise_for_status()
    places = response.json().get("places", [])

    # Rank by actual business-name similarity. Do not accept a cuisine-only match.
    ranked = []
    for place in places:
        actual_name = place.get("displayName", {}).get("text", "")
        score = name_similarity(restaurant["name"], actual_name)
        ranked.append((score, place))
    ranked.sort(key=lambda item: item[0], reverse=True)
    return ranked

def download_photo(session, api_key, photo_name, output_path):
    url = PHOTO_URL.format(photo_name=photo_name)
    response = session.get(
        url,
        params={"maxWidthPx": 1200, "key": api_key},
        timeout=45,
    )
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "")
    if not content_type.startswith("image/"):
        raise ValueError(f"Expected image, received {content_type}")
    output_path.write_bytes(response.content)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--zip", required=True, help="Path to dataset ZIP")
    parser.add_argument("--output", default="restaurant_images")
    parser.add_argument(
        "--min-score", type=float, default=0.82,
        help="Minimum restaurant-name similarity (0 to 1); default 0.82",
    )
    parser.add_argument(
        "--delay", type=float, default=0.2,
        help="Pause between API requests",
    )
    args = parser.parse_args()

    api_key = os.getenv("GOOGLE_MAPS_API_KEY")
    if not api_key:
        raise SystemExit(
            "Missing GOOGLE_MAPS_API_KEY environment variable. "
            "Set it in PowerShell before running."
        )

    zip_path = Path(args.zip)
    if not zip_path.is_file():
        raise SystemExit(f"ZIP file not found: {zip_path}")

    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    restaurants = load_restaurants(zip_path)
    session = requests.Session()
    matched, unmatched, manifest = [], [], []

    print(f"Found {len(restaurants)} restaurants.")
    for index, restaurant in enumerate(restaurants, start=1):
        rid = restaurant["id"]
        name = restaurant["name"]
        city = restaurant["city"]
        print(f"[{index}/{len(restaurants)}] Checking {rid}: {name}, {city}")

        try:
            ranked = search_place(session, api_key, restaurant)
            if not ranked:
                unmatched.append({
                    "id": rid, "name": name, "city": city,
                    "reason": "No Places results",
                })
                continue

            score, place = ranked[0]
            actual_name = place.get("displayName", {}).get("text", "")
            address = place.get("formattedAddress", "")
            photos = place.get("photos", [])

            # A weak name match is not safe enough to attach to the restaurant.
            if score < args.min_score:
                unmatched.append({
                    "id": rid, "name": name, "city": city,
                    "reason": f"Low name similarity ({score:.2f}); "
                              f"best candidate: {actual_name}",
                })
                continue

            if not photos:
                unmatched.append({
                    "id": rid, "name": name, "city": city,
                    "reason": f"Matched {actual_name}, but no photo was returned",
                })
                continue

            # Use the first photo returned by Google Places for this matched place.
            photo_name = photos[0].get("name")
            if not photo_name:
                unmatched.append({
                    "id": rid, "name": name, "city": city,
                    "reason": "Photo reference missing",
                })
                continue

            image_path = output_dir / f"{rid}.jpg"
            download_photo(session, api_key, photo_name, image_path)

            record = {
                "restaurant_id": rid,
                "dataset_name": name,
                "city": city,
                "matched_place_name": actual_name,
                "matched_address": address,
                "name_similarity": round(score, 3),
                "image_file": str(image_path).replace("\\", "/"),
                "google_place_id": place.get("id", ""),
                "photo_reference": photo_name,
                "photo_attribution": photos[0].get("authorAttributions", []),
            }
            matched.append(record)
            manifest.append(record)
            print(f"  MATCH ({score:.2f}): {actual_name} -> {image_path}")

        except requests.HTTPError as exc:
            detail = exc.response.text[:500] if exc.response is not None else str(exc)
            unmatched.append({
                "id": rid, "name": name, "city": city,
                "reason": f"Google API error: {detail}",
            })
            print(f"  API ERROR: {detail}")
        except Exception as exc:
            unmatched.append({
                "id": rid, "name": name, "city": city,
                "reason": str(exc),
            })
            print(f"  ERROR: {exc}")

        time.sleep(args.delay)

    # Save an explicit mapping. Your app should use restaurant_id -> image_file,
    # not match images to restaurants by filename order or array position.
    with (output_dir / "restaurant_image_mapping.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(manifest, file, ensure_ascii=False, indent=2)

    if manifest:
        with (output_dir / "restaurant_image_mapping.csv").open(
            "w", newline="", encoding="utf-8"
        ) as file:
            writer = csv.DictWriter(
                file, fieldnames=[
                    "restaurant_id", "dataset_name", "city",
                    "matched_place_name", "matched_address",
                    "name_similarity", "image_file", "google_place_id",
                    "photo_reference", "photo_attribution",
                ]
            )
            writer.writeheader()
            for row in manifest:
                row = row.copy()
                row["photo_attribution"] = json.dumps(
                    row["photo_attribution"], ensure_ascii=False
                )
                writer.writerow(row)

    with (output_dir / "unmatched_restaurants.csv").open(
        "w", newline="", encoding="utf-8"
    ) as file:
        fields = ["id", "name", "city", "reason"]
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(unmatched)

    print("\nFinished.")
    print(f"Matched and downloaded: {len(matched)}")
    print(f"Skipped for review:     {len(unmatched)}")
    print(f"Output folder:           {output_dir.resolve()}")
    print("Review unmatched_restaurants.csv before using the images.")
    print("Check Google Maps Platform photo attribution/usage requirements.")

if __name__ == "__main__":
    main()
