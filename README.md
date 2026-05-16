# Real-Time AI Exercise Posture Analyzer

This project is a real-time AI-based exercise posture analyzer. It uses OpenCV for video capturing and UI rendering, and MediaPipe Pose for accurate body landmark detection. The analyzer tracks exercises like Squats, Push-ups, and Bicep Curls, providing real-time feedback on your posture, counting repetitions, and scoring your accuracy.

## Features
- **Real-Time Analysis**: Captures webcam feed and analyzes movements instantly.
- **MediaPipe Pose**: High-performance, full-body 3D landmark detection.
- **Multi-Exercise Tracking**: Supports Squats, Push-ups, and Bicep Curls.
- **Dynamic Feedback**: Gives corrective prompts like "Go Lower", "Keep Back Straight", or "Straighten Arms".
- **Rep Counter & Accuracy Score**: Automatically counts valid repetitions and scores your overall form.
- **Clean UI**: Beautiful on-screen display showing stats and pose skeleton.

## File Structure
- `app.py`: Main entry point handling the webcam feed, UI overlay, and user input.
- `pose_detector.py`: Wrapper for the MediaPipe Pose model to detect and extract landmarks.
- `angle_calculator.py`: Helper functions to compute the angle between body joints.
- `exercise_logic.py`: Contains the logic, state machines, and angle thresholds for each exercise type.
- `requirements.txt`: Python dependencies.

## Setup Instructions

### Prerequisites
- Python 3.8 to 3.11 is recommended.
- A working webcam.

### Installation

1. **Clone or create the project folder**
Make sure all Python scripts (`app.py`, `pose_detector.py`, etc.) are in the same directory.

2. **Install dependencies**
Open your terminal or command prompt, navigate to the project directory, and install the required libraries:
```bash
pip install -r requirements.txt
```

### Running the App
In your terminal, run the following command:
```bash
python app.py
```

### Controls
- **`e`**: Press 'e' on your keyboard to toggle between the supported exercises (Squat -> Push-up -> Bicep Curl).
- **`q`**: Press 'q' to quit the application.

## How it Works
The application calculates specific joint angles to determine your posture:
- **Squats**: Uses Knee, Hip, and Ankle angles to ensure you reach a depth of 80°-100°.
- **Push-ups**: Uses Shoulder, Elbow, and Wrist angles to track arm extensions, while monitoring back straightness.
- **Bicep Curls**: Measures the Elbow angle to detect complete arm extension and contraction.
