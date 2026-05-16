from angle_calculator import calculate_angle

class ExerciseLogic:
    def __init__(self):
        """
        Initialize counters and state tracking for different exercises.
        """
        # Count the number of successful repetitions
        self.reps = {"squat": 0, "pushup": 0, "bicep_curl": 0}
        
        # Track the current phase of the movement (e.g., 'up' or 'down')
        self.state = {"squat": None, "pushup": None, "bicep_curl": None}
        
        # Track accuracy score based on correct movements
        self.total_movements = {"squat": 0, "pushup": 0, "bicep_curl": 0}
        self.correct_movements = {"squat": 0, "pushup": 0, "bicep_curl": 0}

    def update_accuracy(self, exercise, is_correct):
        """Update accuracy tracking."""
        self.total_movements[exercise] += 1
        if is_correct:
            self.correct_movements[exercise] += 1

    def get_accuracy(self, exercise):
        """Calculate current accuracy score as percentage."""
        if self.total_movements[exercise] == 0:
            return 100.0
        return (self.correct_movements[exercise] / self.total_movements[exercise]) * 100.0

    def analyze_squat(self, landmarks):
        """
        Analyze Squat posture.
        Uses Hip (24), Knee (26), and Ankle (28) for leg angle.
        Uses Shoulder (12), Hip (24), and Knee (26) for back posture.
        """
        if not landmarks or 24 not in landmarks or 26 not in landmarks or 28 not in landmarks:
            return "Please stand in frame", None

        # Extract landmark coordinates (using right side for demonstration)
        shoulder = landmarks[12]
        hip = landmarks[24]
        knee = landmarks[26]
        ankle = landmarks[28]

        # Calculate joint angles
        knee_angle = calculate_angle(hip, knee, ankle)
        hip_angle = calculate_angle(shoulder, hip, knee)
        
        feedback = "Ready"
        is_posture_correct = True
        
        # Check back posture (should not lean forward too much)
        # Normal straight standing is ~180, deep squat might be around ~60-90
        # Let's flag if it drops too low (e.g., < 50)
        if hip_angle < 50:
            feedback = "Keep Back Straight"
            is_posture_correct = False
            self.update_accuracy("squat", False)
            return feedback, knee_angle
            
        # Squat Logic
        # Standing phase
        if knee_angle > 160:
            self.state["squat"] = "up"
            feedback = "Go Lower"
            
        # Descending phase
        elif 100 < knee_angle <= 160:
            feedback = "Go Lower"
            if self.state["squat"] == "up":
                self.state["squat"] = "down" # Transitions to down as they begin descent
                
        # Correct squat depth (80-100 degrees)
        elif 80 <= knee_angle <= 100:
            feedback = "Correct Posture"
            self.update_accuracy("squat", True)
            if self.state["squat"] == "down":
                self.state["squat"] = "bottom"
                
        # Too low depth (< 80 degrees)
        elif knee_angle < 80:
            feedback = "Too Low"
            self.update_accuracy("squat", False)
            if self.state["squat"] == "down":
                self.state["squat"] = "bottom"

        # Going back up and counting rep
        if knee_angle > 160 and self.state["squat"] == "bottom":
            self.state["squat"] = "up"
            self.reps["squat"] += 1
            feedback = "Rep Completed!"
             
        return feedback, knee_angle

    def analyze_pushup(self, landmarks):
        """
        Analyze Push-up posture.
        Uses Shoulder (12), Elbow (14), and Wrist (16) for arm angle.
        Uses Shoulder (12), Hip (24), and Knee (26) for body straightness.
        """
        if not landmarks or 12 not in landmarks or 14 not in landmarks or 16 not in landmarks:
            return "Please get in frame", None
            
        shoulder = landmarks[12]
        elbow = landmarks[14]
        wrist = landmarks[16]
        hip = landmarks[24]
        knee = landmarks[26]
        
        elbow_angle = calculate_angle(shoulder, elbow, wrist)
        body_angle = calculate_angle(shoulder, hip, knee)
        
        feedback = "Ready"
        
        # Check back straightness
        if body_angle < 150:
            feedback = "Keep Back Straight"
            self.update_accuracy("pushup", False)
            return feedback, elbow_angle
            
        # Arm extended
        if elbow_angle > 160:
            self.state["pushup"] = "up"
            feedback = "Go Lower"
            
        # Going down
        if 90 <= elbow_angle <= 160:
             if self.state["pushup"] == "up":
                 self.state["pushup"] = "down"
             feedback = "Go Lower"
             
        # Proper push-up depth (below 90)
        if elbow_angle < 90:
            feedback = "Correct Posture"
            self.update_accuracy("pushup", True)
            if self.state["pushup"] in ["up", "down"]:
                self.state["pushup"] = "bottom"
                
        # Coming up and completing rep
        if elbow_angle > 160 and self.state["pushup"] == "bottom":
            self.state["pushup"] = "up"
            self.reps["pushup"] += 1
            feedback = "Rep Completed!"
            
        return feedback, elbow_angle

    def analyze_bicep_curl(self, landmarks):
        """
        Analyze Bicep Curl posture.
        Uses Shoulder (12), Elbow (14), and Wrist (16).
        """
        if not landmarks or 12 not in landmarks or 14 not in landmarks or 16 not in landmarks:
            return "Please get in frame", None
            
        shoulder = landmarks[12]
        elbow = landmarks[14]
        wrist = landmarks[16]
        
        elbow_angle = calculate_angle(shoulder, elbow, wrist)
        
        feedback = "Ready"
        
        # Arm extended
        if elbow_angle > 150:
            feedback = "Straighten Arms"
            if self.state["bicep_curl"] == "up":
                self.state["bicep_curl"] = "down"
            else:
                self.state["bicep_curl"] = "down"
                
        # Arm curling
        if 45 <= elbow_angle <= 150:
             feedback = "Curl up"
             
        # Arm fully curled
        if elbow_angle < 45:
            feedback = "Correct Posture"
            self.update_accuracy("bicep_curl", True)
            if self.state["bicep_curl"] == "down":
                self.state["bicep_curl"] = "up"
                
        # Going back down and completing rep
        if elbow_angle > 150 and self.state["bicep_curl"] == "up":
            self.state["bicep_curl"] = "down"
            self.reps["bicep_curl"] += 1
            feedback = "Rep Completed!"
            
        return feedback, elbow_angle
