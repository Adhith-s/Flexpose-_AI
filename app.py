from flask import Flask, render_template, Response, request, jsonify
import cv2
import mediapipe as mp
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python.vision import PoseLandmarker, PoseLandmarkerOptions, RunningMode
from mediapipe import Image as MpImage
import numpy as np
import math
import os
import base64
import sqlite3
from datetime import datetime

app = Flask(__name__)

def init_db():
    conn = sqlite3.connect('sessions.db')
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            exercise TEXT,
            reps INTEGER,
            accuracy TEXT,
            calories INTEGER
        )
    ''')
    conn.commit()
    conn.close()

init_db()

# ===== Pose Connections for Drawing =====
POSE_CONNECTIONS = [
    (0,1),(1,2),(2,3),(3,7),(0,4),(4,5),(5,6),(6,8),
    (9,10),(11,12),(11,13),(13,15),(15,17),(15,19),(15,21),
    (12,14),(14,16),(16,18),(16,20),(16,22),
    (11,23),(12,24),(23,24),(23,25),(24,26),(25,27),(26,28),
    (27,29),(28,30),(29,31),(30,32),(27,31),(28,32)
]

# ===== Shared State =====
class WorkoutState:
    def __init__(self):
        self.exercise = 'squat'
        self.reps = 0
        self.state = None
        self.feedback = "Waiting..."
        self.color = (255, 204, 0)  # Cyan BGR
        self.angle = 0
        self.world_landmarks = []

workout = WorkoutState()

def calculate_angle(a, b, c):
    """Calculate 3D angle between three landmarks."""
    ba = np.array([a.x - b.x, a.y - b.y, getattr(a, 'z', 0) - getattr(b, 'z', 0)])
    bc = np.array([c.x - b.x, c.y - b.y, getattr(c, 'z', 0) - getattr(b, 'z', 0)])
    cosine = np.dot(ba, bc) / (np.linalg.norm(ba) * np.linalg.norm(bc) + 1e-6)
    return np.degrees(np.arccos(np.clip(cosine, -1.0, 1.0)))

def analyze_pose(landmarks, exercise_type='squat'):
    """Analyze posture."""
    feedback = "Good Form!"
    color = (0, 255, 136)
    angle = 0
    suggestions = []

    if exercise_type == 'squat':
        hip = landmarks[24]
        knee = landmarks[26]
        ankle = landmarks[28]
        shoulder = landmarks[12]
        knee_angle = calculate_angle(hip, knee, ankle)
        hip_angle = calculate_angle(shoulder, hip, knee)
        angle = int(knee_angle)

        if hip_angle < 50:
            feedback = "Keep Back Straight!"
            color = (0, 0, 255)
            suggestions = ["Your torso is leaning too far forward.", "Engage your core and lift your chest.", "Look straight ahead to align your spine."]
        elif knee_angle < 90:
            feedback = "Deep Squat!"
            color = (0, 255, 136)
            suggestions = ["Excellent depth! Keep your weight on your heels.", "Push back up explosively."]
        elif knee_angle > 160:
            feedback = "Standing"
            color = (255, 204, 0)
            suggestions = ["Ready to start. Keep feet shoulder-width apart."]
        else:
            feedback = "Go Lower!"
            color = (0, 255, 255)
            suggestions = ["You are only half-way down.", "Drop your hips until your thighs are parallel to the floor.", "Check the green Ghost Skeleton for the exact depth."]

    elif exercise_type == 'pushup':
        shoulder = landmarks[12]
        elbow = landmarks[14]
        wrist = landmarks[16]
        elbow_angle = calculate_angle(shoulder, elbow, wrist)
        angle = int(elbow_angle)
        if elbow_angle < 90:
            feedback = "Push Up Now!"
            color = (0, 255, 136)
            suggestions = ["Great depth. Now push through your palms to return to start.", "Keep your body in a straight line."]
        elif elbow_angle > 160:
            feedback = "Arms Extended"
            color = (255, 204, 0)
            suggestions = ["Starting position. Lower your body slowly.", "Keep your elbows tucked slightly towards your sides."]
        else:
            feedback = "Lower your body"
            color = (0, 255, 255)
            suggestions = ["Bend your elbows more.", "Your chest should almost touch the floor.", "Follow the Ghost Skeleton's elbow bend."]

    elif exercise_type == 'bicep_curl':
        shoulder = landmarks[12]
        elbow = landmarks[14]
        wrist = landmarks[16]
        curl_angle = calculate_angle(shoulder, elbow, wrist)
        angle = int(curl_angle)
        if curl_angle < 40:
            feedback = "Full Curl!"
            color = (0, 255, 136)
            suggestions = ["Good squeeze at the top.", "Slowly lower the weight back down."]
        elif curl_angle > 140:
            feedback = "Curl Up!"
            color = (255, 204, 0)
            suggestions = ["Arms are fully extended.", "Contract your biceps and lift.", "Keep your elbows pinned to your sides."]
        else:
            feedback = "Keep Curling"
            color = (0, 255, 255)
            suggestions = ["You are mid-curl.", "Complete the full range of motion up to your shoulders."]

    return feedback, color, angle, suggestions

def rotate_point_around_axis(point, origin, axis, theta_degrees):
    p = np.array(point) - np.array(origin)
    axis = np.array(axis)
    axis_norm = np.linalg.norm(axis)
    if axis_norm < 1e-5: return point
    axis = axis / axis_norm
    theta = np.radians(theta_degrees)
    v_rot = p * np.cos(theta) + np.cross(axis, p) * np.sin(theta) + axis * np.dot(axis, p) * (1 - np.cos(theta))
    return (v_rot + np.array(origin)).tolist()

def generate_ideal_landmarks(wl, exercise, current_angle):
    if not wl: return []
    ideal_wl = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in wl]
    
    def pt(idx): return [ideal_wl[idx]['x'], ideal_wl[idx]['y'], ideal_wl[idx]['z']]
    def set_pt(idx, val): ideal_wl[idx]['x'], ideal_wl[idx]['y'], ideal_wl[idx]['z'] = val[0], val[1], val[2]
    
    if exercise == 'squat':
        target = 90
        diff = target - current_angle
        if diff < -15:  # only correct if they are too high (angle too large)
            for side in [(24,26,28, [28,30,32]), (23,25,27, [27,29,31])]:
                hip, knee, ankle, foot_pts = side
                v_femur = np.array(pt(knee)) - np.array(pt(hip))
                v_tibia = np.array(pt(ankle)) - np.array(pt(knee))
                axis = np.cross(v_femur, v_tibia)
                for p_idx in [ankle] + foot_pts:
                    set_pt(p_idx, rotate_point_around_axis(pt(p_idx), pt(knee), axis, diff))
                    
    elif exercise == 'pushup' or exercise == 'bicep_curl':
        target = 90 if exercise == 'pushup' else 40
        diff = target - current_angle
        # correct if angle is too large (pushup) or too large/small (curl)
        if diff < -15 or (exercise == 'bicep_curl' and diff > 15):
            for side in [(12,14,16, [16,18,20,22]), (11,13,15, [15,17,19,21])]:
                shoulder, elbow, wrist, hand_pts = side
                v_humerus = np.array(pt(elbow)) - np.array(pt(shoulder))
                v_radius = np.array(pt(wrist)) - np.array(pt(elbow))
                axis = np.cross(v_humerus, v_radius)
                for p_idx in [wrist] + hand_pts:
                    set_pt(p_idx, rotate_point_around_axis(pt(p_idx), pt(elbow), axis, diff))
                    
    return ideal_wl

def draw_landmarks_on_frame(frame, landmarks, h, w, color=(0, 255, 136)):
    """Draw skeleton on frame."""
    points = []
    for lm in landmarks:
        px, py = int(lm.x * w), int(lm.y * h)
        points.append((px, py))
        cv2.circle(frame, (px, py), 4, (255, 255, 255), -1)
        cv2.circle(frame, (px, py), 6, color, 1)
    
    for (i, j) in POSE_CONNECTIONS:
        if i < len(points) and j < len(points):
            cv2.line(frame, points[i], points[j], color, 3)

def map_3d_to_2d(world_landmarks_3d, landmarks_2d, h, w):
    """Orthographic projection to map 3D ideal points to 2D image space."""
    points_2d = []
    if not world_landmarks_3d or not landmarks_2d: return []
    
    dist_2d_x = abs(landmarks_2d[23].x * w - landmarks_2d[24].x * w)
    dist_3d_x = abs(world_landmarks_3d[23]['x'] - world_landmarks_3d[24]['x'])
    scale_x = dist_2d_x / (dist_3d_x + 1e-6)

    dist_2d_y = abs(landmarks_2d[11].y * h - landmarks_2d[23].y * h)
    dist_3d_y = abs(world_landmarks_3d[11]['y'] - world_landmarks_3d[23]['y'])
    scale_y = dist_2d_y / (dist_3d_y + 1e-6)
    
    cx_2d = (landmarks_2d[23].x * w + landmarks_2d[24].x * w) / 2
    cy_2d = (landmarks_2d[23].y * h + landmarks_2d[24].y * h) / 2
    
    cx_3d = (world_landmarks_3d[23]['x'] + world_landmarks_3d[24]['x']) / 2
    cy_3d = (world_landmarks_3d[23]['y'] + world_landmarks_3d[24]['y']) / 2

    for lm3d in world_landmarks_3d:
        px = cx_2d + (lm3d['x'] - cx_3d) * scale_x
        py = cy_2d + (lm3d['y'] - cy_3d) * scale_y
        points_2d.append((int(px), int(py)))
        
    return points_2d

def draw_ghost_on_frame(frame, ideal_points_2d):
    """Draw the translucent green ghost skeleton on the 2D image."""
    color = (0, 255, 136) # Glowing green
    overlay = frame.copy()
    
    for (i, j) in POSE_CONNECTIONS:
        if i < len(ideal_points_2d) and j < len(ideal_points_2d):
            cv2.line(overlay, ideal_points_2d[i], ideal_points_2d[j], color, 4, cv2.LINE_AA)
            
    for pt in ideal_points_2d:
        cv2.circle(overlay, pt, 6, color, -1)
        
    cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/set_exercise', methods=['POST'])
def set_exercise():
    data = request.json
    workout.exercise = data.get('exercise', 'squat')
    workout.reps = 0
    return jsonify({"status": "success", "exercise": workout.exercise})

@app.route('/get_stats')
def get_stats():
    # Convert BGR tuple to HEX for frontend CSS
    b, g, r = workout.color
    hex_color = f"#{r:02x}{g:02x}{b:02x}"
    
    return jsonify({
        "reps": workout.reps,
        "angle": workout.angle,
        "feedback": workout.feedback,
        "color": hex_color,
        "landmarks_3d": workout.world_landmarks
    })

@app.route('/upload', methods=['POST'])
def upload_image():
    if 'image' not in request.files:
        return jsonify({"error": "No image uploaded"}), 400
    
    file = request.files['image']
    exercise = request.form.get('exercise', 'squat')
    
    # Read image
    img_bytes = file.read()
    nparr = np.frombuffer(img_bytes, np.uint8)
    img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    h, w = img.shape[:2]

    # Initialize Landmarker for Image Mode
    options = PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_path='pose_landmarker.task'),
        running_mode=RunningMode.IMAGE,
        num_poses=1,
        min_pose_detection_confidence=0.5
    )
    
    with PoseLandmarker.create_from_options(options) as landmarker:
        mp_image = MpImage(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(img, cv2.COLOR_BGR2RGB))
        results = landmarker.detect(mp_image)

        if results.pose_landmarks and results.pose_world_landmarks:
            landmarks_2d = results.pose_landmarks[0]
            landmarks_3d = results.pose_world_landmarks[0]
            
            # Use true 3D world landmarks for mathematically accurate analysis
            feedback, color, angle, suggestions = analyze_pose(landmarks_3d, exercise)
            
            # Draw using 2D landmarks on the image
            draw_landmarks_on_frame(img, landmarks_2d, h, w, color)

            # Draw feedback on image
            cv2.rectangle(img, (10, 10), (450, 120), (0, 0, 0), -1)
            cv2.putText(img, f"Exercise: {exercise}", (20, 40), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
            cv2.putText(img, f"Status: {feedback}", (20, 75), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            cv2.putText(img, f"Angle: {angle}deg", (20, 105), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (200, 200, 200), 2)

            world_landmarks = []
            ideal_world_landmarks = []
            if results.pose_world_landmarks and len(results.pose_world_landmarks) > 0:
                wl = results.pose_world_landmarks[0]
                world_landmarks = [{"x": lm.x, "y": lm.y, "z": lm.z} for lm in wl]
                ideal_world_landmarks = generate_ideal_landmarks(wl, exercise, angle)
                
                # Project the ideal 3D skeleton back onto the 2D image for visual correction!
                ideal_points_2d = map_3d_to_2d(ideal_world_landmarks, landmarks_2d, h, w)
                
                # Check if correction was actually made (ghost is different from actual)
                if exercise == 'squat' and (90 - angle) < -15:
                    draw_ghost_on_frame(img, ideal_points_2d)
                elif (exercise == 'pushup' and (90 - angle) < -15) or (exercise == 'bicep_curl' and abs(40 - angle) > 15):
                    draw_ghost_on_frame(img, ideal_points_2d)

            _, buffer = cv2.imencode('.jpg', img)
            img_base64 = base64.b64encode(buffer).decode('utf-8')

            b, g, r = color
            hex_color = f"#{r:02x}{g:02x}{b:02x}"

            return jsonify({
                "status": "success",
                "image": img_base64,
                "feedback": feedback,
                "angle": angle,
                "color": hex_color,
                "landmarks_3d": world_landmarks,
                "ideal_landmarks_3d": ideal_world_landmarks,
                "suggestions": suggestions
            })
        else:
            return jsonify({"error": "No pose detected in image"}), 400

@app.route('/save_session', methods=['POST'])
def save_session():
    data = request.json
    try:
        conn = sqlite3.connect('sessions.db')
        c = conn.cursor()
        c.execute('''
            INSERT INTO sessions (date, exercise, reps, accuracy, calories)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            datetime.now().strftime("%Y-%m-%d %H:%M"),
            data.get('exercise', 'unknown'),
            data.get('reps', 0),
            data.get('accuracy', '100%'),
            data.get('calories', 0)
        ))
        conn.commit()
        conn.close()
        return jsonify({"status": "success"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/get_sessions', methods=['GET'])
def get_sessions():
    try:
        conn = sqlite3.connect('sessions.db')
        c = conn.cursor()
        c.execute('SELECT date, exercise, reps, accuracy, calories FROM sessions ORDER BY id DESC LIMIT 10')
        rows = c.fetchall()
        conn.close()
        
        sessions = []
        for r in rows:
            sessions.append({
                "date": r[0],
                "exercise": r[1].replace('_', ' ').title(),
                "reps": r[2],
                "accuracy": r[3],
                "calories": r[4]
            })
        return jsonify({"status": "success", "sessions": sessions})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("==================================================")
    print("     FLEXPOSE AI - Posture Analyzer Started       ")
    print("==================================================")
    print(">>> Open: http://localhost:5000")
    print("==================================================")
    app.run(debug=True, host='localhost', port=5000, threaded=True)
