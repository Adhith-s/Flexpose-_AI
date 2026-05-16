import cv2
import mediapipe as mp

class PoseDetector:
    def __init__(self, static_image_mode=False, model_complexity=1, smooth_landmarks=True, 
                 min_detection_confidence=0.5, min_tracking_confidence=0.5):
        """
        Initializes the MediaPipe Pose object with specified parameters.
        """
        self.mp_pose = mp.solutions.pose
        self.mp_draw = mp.solutions.drawing_utils
        self.pose = self.mp_pose.Pose(
            static_image_mode=static_image_mode,
            model_complexity=model_complexity,
            smooth_landmarks=smooth_landmarks,
            min_detection_confidence=min_detection_confidence,
            min_tracking_confidence=min_tracking_confidence
        )

    def find_pose(self, img, draw=True):
        """
        Processes the image to detect human pose.
        
        Args:
            img: The BGR image from OpenCV.
            draw: Whether to draw the landmarks and connections on the image.
            
        Returns:
            The image with drawn landmarks (if draw=True).
        """
        # MediaPipe expects RGB images
        img_rgb = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
        self.results = self.pose.process(img_rgb)
        
        if self.results.pose_landmarks and draw:
            # Draw the landmarks and the skeletal connections
            self.mp_draw.draw_landmarks(
                img, 
                self.results.pose_landmarks, 
                self.mp_pose.POSE_CONNECTIONS,
                self.mp_draw.DrawingSpec(color=(245, 117, 66), thickness=2, circle_radius=2), # Landmarks
                self.mp_draw.DrawingSpec(color=(245, 66, 230), thickness=2, circle_radius=2)  # Connections
            )
        return img

    def get_landmarks(self, img):
        """
        Extracts the coordinates of the detected landmarks.
        
        Args:
            img: The original image to extract width and height.
            
        Returns:
            lm_list: List of all landmarks in format [id, x, y].
            lm_dict: Dictionary mapping landmark IDs to [x, y] coordinates for easier access.
        """
        lm_list = []
        lm_dict = {}
        if self.results.pose_landmarks:
            for id, lm in enumerate(self.results.pose_landmarks.landmark):
                h, w, c = img.shape
                # Convert normalized coordinates (0-1) to pixel coordinates
                cx, cy = int(lm.x * w), int(lm.y * h)
                lm_list.append([id, cx, cy])
                lm_dict[id] = [cx, cy]
                
        return lm_list, lm_dict
