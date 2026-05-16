import os
import shutil
import glob
import hashlib

brain_dir = r"C:\Users\sunil\.gemini\antigravity\brain\7c21c184-1bec-403a-a77f-f24ff11b50ac"
dest_dir = r"d:\projects\machine learning project\ai-posture-analyzer\static\frames"

os.makedirs(dest_dir, exist_ok=True)

# Get all jpgs, sorted by modification time to preserve animation sequence
jpgs = sorted(glob.glob(os.path.join(brain_dir, "*.jpg")), key=os.path.getmtime)

# User wants to discard the zooming frames (the ones after 56)
jpgs = jpgs[:56]

# Deduplicate based on exact file contents
unique_jpgs = []
seen_hashes = set()
for img in jpgs:
    with open(img, 'rb') as f:
        file_hash = hashlib.md5(f.read()).hexdigest()
    if file_hash not in seen_hashes:
        seen_hashes.add(file_hash)
        unique_jpgs.append(img)

# Clear existing frames
for f in glob.glob(os.path.join(dest_dir, "*.jpg")):
    os.remove(f)

for i, img in enumerate(unique_jpgs):
    frame_num = str(i + 1).zfill(3)
    dest_path = os.path.join(dest_dir, f"frame_{frame_num}.jpg")
    shutil.copy2(img, dest_path)

print(f"Copied {len(unique_jpgs)} unique frames (filtered from 56).")
