import numpy as np

def calculate_angle(a, b, c):
    """
    Calculate the angle between three points.
    
    Args:
        a: First point [x, y]
        b: Middle point (vertex) [x, y]
        c: End point [x, y]
        
    Returns:
        The angle in degrees (0 to 180).
    """
    a = np.array(a)
    b = np.array(b)
    c = np.array(c)
    
    # Calculate radians using arctan2
    radians = np.arctan2(c[1] - b[1], c[0] - b[0]) - np.arctan2(a[1] - b[1], a[0] - b[0])
    
    # Convert to degrees and absolute value
    angle = np.abs(radians * 180.0 / np.pi)
    
    # Normalize the angle to be between 0 and 180
    if angle > 180.0:
        angle = 360 - angle
        
    return angle
