import cv2
import glob
import os
import shutil
import numpy as np

brain_dir = r"C:\Users\sunil\.gemini\antigravity\brain\7c21c184-1bec-403a-a77f-f24ff11b50ac"
dest_dir = r"d:\projects\machine learning project\ai-posture-analyzer\static\frames"

os.makedirs(dest_dir, exist_ok=True)

# Get all jpgs, sorted by modification time to preserve animation sequence
jpgs = sorted(glob.glob(os.path.join(brain_dir, "*.jpg")), key=os.path.getmtime)

# User wants to discard the zooming frames (the ones after 56)
jpgs = jpgs[:56]

def mse(imageA, imageB):
    err = np.sum((imageA.astype("float") - imageB.astype("float")) ** 2)
    err /= float(imageA.shape[0] * imageA.shape[1])
    return err

unique_jpgs = []
prev_img = None
errors = []

for img_path in jpgs:
    img = cv2.imread(img_path)
    if img is None: continue
    img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    
    if prev_img is None:
        unique_jpgs.append(img_path)
        prev_img = img
    else:
        error = mse(img, prev_img)
        errors.append(error)
        # If error is very small, it's a visual duplicate
        if error > 20.0:  # Threshold for visual difference
            unique_jpgs.append(img_path)
            prev_img = img

# Clear existing frames
for f in glob.glob(os.path.join(dest_dir, "*.jpg")):
    os.remove(f)

for i, img in enumerate(unique_jpgs):
    frame_num = str(i + 1).zfill(3)
    dest_path = os.path.join(dest_dir, f"frame_{frame_num}.jpg")
    shutil.copy2(img, dest_path)

print(f"Copied {len(unique_jpgs)} visually unique frames (filtered from {len(jpgs)}).")
# print("Errors between consecutive original frames:", [round(e, 2) for e in errors])
