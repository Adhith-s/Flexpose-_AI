// Cinematic Loader Variables
const loaderContainer = document.getElementById('cinematic-loader');
const loaderProgress = document.getElementById('loader-progress');
const loaderStatus = document.getElementById('loader-status');

const videoElement = document.getElementsByClassName('input_video')[0];
const canvasElement = document.getElementsByClassName('output_canvas')[0];
const canvasCtx = canvasElement.getContext('2d');

const exerciseSelect = document.getElementById('exerciseSelect');
const repCountEl = document.getElementById('repCount');
const statusTextEl = document.getElementById('statusText');
const angleTextEl = document.getElementById('angleText');
const accuracyScoreEl = document.getElementById('accuracyScore');
const statusCard = document.querySelector('.status-card');

let currentExercise = 'squat';
let reps = { squat: 0, pushup: 0, bicep_curl: 0, lunge: 0, plank: 0 };
let state = { squat: null, pushup: null, bicep_curl: null, lunge: null, plank: null };
let totalMovements = 0;
let correctMovements = 0;
let currentFeedbackColor = 'rgba(0, 243, 255, 0.8)';

// ===== VOICE COACH =====
let voiceEnabled = false;
let lastSpokenFeedback = '';
let lastSpeechTime = 0;
const SPEECH_COOLDOWN = 2500; // ms between voice prompts

function speak(text) {
    if (!voiceEnabled || !window.speechSynthesis) return;
    const now = Date.now();
    if (text === lastSpokenFeedback && now - lastSpeechTime < SPEECH_COOLDOWN) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 1.1;
    utterance.pitch = 1.0;
    utterance.volume = 0.9;
    window.speechSynthesis.speak(utterance);
    lastSpokenFeedback = text;
    lastSpeechTime = now;
    showVoiceNotification(text);
}

const voiceNotification = document.getElementById('voice-notification');
const voiceTextEl = document.getElementById('voice-text');
let voiceNotifTimeout;

function showVoiceNotification(text) {
    voiceTextEl.innerText = '🎙️ ' + text;
    voiceNotification.classList.remove('hidden');
    voiceNotification.classList.add('visible');
    clearTimeout(voiceNotifTimeout);
    voiceNotifTimeout = setTimeout(() => {
        voiceNotification.classList.remove('visible');
        voiceNotification.classList.add('hidden');
    }, 2000);
}

document.getElementById('voice-toggle').addEventListener('click', (e) => {
    voiceEnabled = !voiceEnabled;
    e.target.classList.toggle('active', voiceEnabled);
    if (voiceEnabled) speak("Voice coach activated");
});

// ===== WORKOUT TIMER =====
let workoutStartTime = null;
let timerInterval = null;
let elapsedBeforePause = 0;
const timerEl = document.getElementById('workoutTimer');
const timerStartBtn = document.getElementById('timer-start');
const timerPauseBtn = document.getElementById('timer-pause');
const timerResetBtn = document.getElementById('timer-reset');

function formatTime(totalSeconds) {
    const mins = String(Math.floor(totalSeconds / 60)).padStart(2, '0');
    const secs = String(totalSeconds % 60).padStart(2, '0');
    return `${mins}:${secs}`;
}

function startWorkoutTimer() {
    if (timerInterval) return;
    workoutStartTime = Date.now();
    timerInterval = setInterval(() => {
        const total = elapsedBeforePause + Math.floor((Date.now() - workoutStartTime) / 1000);
        timerEl.innerText = formatTime(total);
    }, 1000);
    timerStartBtn.disabled = true;
    timerStartBtn.classList.add('active-timer');
    timerPauseBtn.disabled = false;
}

function pauseWorkoutTimer() {
    if (!timerInterval) return;
    elapsedBeforePause += Math.floor((Date.now() - workoutStartTime) / 1000);
    clearInterval(timerInterval);
    timerInterval = null;
    timerStartBtn.disabled = false;
    timerStartBtn.classList.remove('active-timer');
    timerStartBtn.innerText = '▶ RESUME';
    timerPauseBtn.disabled = true;
}

function resetWorkoutTimer() {
    clearInterval(timerInterval);
    timerInterval = null;
    workoutStartTime = null;
    elapsedBeforePause = 0;
    timerEl.innerText = '00:00';
    timerStartBtn.disabled = false;
    timerStartBtn.classList.remove('active-timer');
    timerStartBtn.innerText = '▶ START';
    timerPauseBtn.disabled = true;
}

timerStartBtn.addEventListener('click', startWorkoutTimer);
timerPauseBtn.addEventListener('click', pauseWorkoutTimer);
timerResetBtn.addEventListener('click', resetWorkoutTimer);

function getElapsedTime() {
    if (!workoutStartTime && elapsedBeforePause === 0) return '00:00';
    const total = elapsedBeforePause + (workoutStartTime ? Math.floor((Date.now() - workoutStartTime) / 1000) : 0);
    return formatTime(total);
}

// ===== SESSION DASHBOARD =====
const CALORIES_PER_REP = { squat: 0.32, pushup: 0.29, bicep_curl: 0.15, lunge: 0.28, plank: 0.5 };

function getTotalReps() {
    return Object.values(reps).reduce((a, b) => a + b, 0);
}

function getCalories() {
    let total = 0;
    for (const ex in reps) total += reps[ex] * (CALORIES_PER_REP[ex] || 0.2);
    return Math.round(total);
}

function loadSessionHistory() {
    return JSON.parse(localStorage.getItem('flexpose_sessions') || '[]');
}

function saveSession() {
    const sessions = loadSessionHistory();
    sessions.unshift({
        date: new Date().toLocaleString(),
        totalReps: getTotalReps(),
        duration: getElapsedTime(),
        accuracy: accuracyScoreEl.innerText,
        calories: getCalories(),
        exercises: { ...reps }
    });
    if (sessions.length > 20) sessions.length = 20;
    localStorage.setItem('flexpose_sessions', JSON.stringify(sessions));
    renderSessionHistory();
}

function renderSessionHistory() {
    const container = document.getElementById('session-history');
    const sessions = loadSessionHistory();
    if (sessions.length === 0) {
        container.innerHTML = '<p class="empty-history">No previous sessions recorded yet.</p>';
        return;
    }
    container.innerHTML = sessions.map(s => `
        <div class="history-item">
            <span class="history-date">${s.date}</span>
            <div class="history-stats">
                <span>${s.totalReps} reps</span>
                <span>${s.duration}</span>
                <span>${s.calories} cal</span>
            </div>
        </div>
    `).join('');
}

function updateDashboard() {
    document.getElementById('dash-total-reps').innerText = getTotalReps();
    document.getElementById('dash-duration').innerText = getElapsedTime();
    document.getElementById('dash-accuracy').innerText = accuracyScoreEl.innerText;
    document.getElementById('dash-calories').innerText = getCalories();
}

// Dashboard Modal
const dashboardModal = document.getElementById('dashboard-modal');
document.getElementById('dashboard-toggle').addEventListener('click', () => {
    updateDashboard();
    renderSessionHistory();
    dashboardModal.classList.remove('hidden');
});
document.getElementById('dashboard-close').addEventListener('click', () => {
    dashboardModal.classList.add('hidden');
});
dashboardModal.addEventListener('click', (e) => {
    if (e.target === dashboardModal) dashboardModal.classList.add('hidden');
});
document.getElementById('save-session-btn').addEventListener('click', () => {
    saveSession();
    speak("Session saved");
});

exerciseSelect.addEventListener('change', (e) => {
    currentExercise = e.target.value;
    repCountEl.innerText = reps[currentExercise];
    setStatus('Ready', '#ffcc00');
    state[currentExercise] = null;
});

function calculateAngle(a, b, c) {
    let radians = Math.atan2(c.y - b.y, c.x - b.x) - Math.atan2(a.y - b.y, a.x - b.x);
    let angle = Math.abs(radians * 180.0 / Math.PI);
    if (angle > 180.0) angle = 360.0 - angle;
    return angle;
}

function updateAccuracy(isCorrect) {
    totalMovements++;
    if (isCorrect) correctMovements++;
    let acc = (correctMovements / totalMovements) * 100;
    accuracyScoreEl.innerText = `${Math.round(acc)}%`;
}

function setStatus(text, color) {
    const statusText = document.getElementById('status-text');
    const debugLog = document.getElementById('debug-log');
    if (statusText) {
        statusText.innerText = text;
        statusText.style.color = color;
    }
    if (debugLog && text.startsWith("ERROR")) {
        debugLog.innerText = "Log: " + text;
    }
    statusTextEl.innerText = text;
    statusTextEl.style.color = color;
    statusTextEl.style.textShadow = `0 0 15px ${color}80`;
    statusCard.style.setProperty('--card-accent', color);
}

function analyzePosture(landmarks) {
    let feedback = "Ready";
    let color = "#ffcc00";
    let currentAngle = 0;

    if (currentExercise === 'squat') {
        const shoulder = landmarks[12];
        const hip = landmarks[24];
        const knee = landmarks[26];
        const ankle = landmarks[28];

        if (!hip || !knee || !ankle) return;

        let kneeAngle = calculateAngle(hip, knee, ankle);
        let hipAngle = calculateAngle(shoulder, hip, knee);
        currentAngle = Math.round(kneeAngle);

        if (hipAngle < 50) {
            feedback = "Keep Back Straight";
            color = "#ff0055";
            updateAccuracy(false);
        } else {
            if (kneeAngle > 160) {
                state.squat = "up";
                feedback = "Go Lower";
                color = "#ffcc00";
            } else if (kneeAngle > 100 && kneeAngle <= 160) {
                feedback = "Go Lower";
                color = "#ffcc00";
                if (state.squat === "up") state.squat = "down";
            } else if (kneeAngle >= 80 && kneeAngle <= 100) {
                feedback = "Perfect Depth!";
                color = "#00ff88";
                updateAccuracy(true);
                if (state.squat === "down") state.squat = "bottom";
            } else if (kneeAngle < 80) {
                feedback = "Too Low!";
                color = "#ff0055";
                updateAccuracy(false);
                if (state.squat === "down") state.squat = "bottom";
            }

            if (kneeAngle > 160 && state.squat === "bottom") {
                state.squat = "up";
                reps.squat++;
                repCountEl.innerText = reps.squat;
                feedback = "Rep Completed!";
                color = "#00f3ff";
            }
        }
    } 
    else if (currentExercise === 'pushup') {
        const shoulder = landmarks[12];
        const elbow = landmarks[14];
        const wrist = landmarks[16];
        const hip = landmarks[24];
        const knee = landmarks[26];

        if (!shoulder || !elbow || !wrist || !hip || !knee) return;

        let elbowAngle = calculateAngle(shoulder, elbow, wrist);
        let bodyAngle = calculateAngle(shoulder, hip, knee);
        currentAngle = Math.round(elbowAngle);

        if (bodyAngle < 150) {
            feedback = "Keep Back Straight";
            color = "#ff0055";
            updateAccuracy(false);
        } else {
            if (elbowAngle > 160) {
                state.pushup = "up";
                feedback = "Go Lower";
                color = "#ffcc00";
            }
            if (elbowAngle >= 90 && elbowAngle <= 160) {
                if (state.pushup === "up") state.pushup = "down";
                feedback = "Go Lower";
                color = "#ffcc00";
            }
            if (elbowAngle < 90) {
                feedback = "Perfect Depth!";
                color = "#00ff88";
                updateAccuracy(true);
                if (state.pushup === "up" || state.pushup === "down") state.pushup = "bottom";
            }
            if (elbowAngle > 160 && state.pushup === "bottom") {
                state.pushup = "up";
                reps.pushup++;
                repCountEl.innerText = reps.pushup;
                feedback = "Rep Completed!";
                color = "#00f3ff";
            }
        }
    }
    else if (currentExercise === 'bicep_curl') {
        const shoulder = landmarks[12];
        const elbow = landmarks[14];
        const wrist = landmarks[16];

        if (!shoulder || !elbow || !wrist) return;

        let elbowAngle = calculateAngle(shoulder, elbow, wrist);
        currentAngle = Math.round(elbowAngle);

        if (elbowAngle > 150) {
            feedback = "Straighten Arms";
            color = "#ffcc00";
            state.bicep_curl = "down";
        }
        if (elbowAngle >= 45 && elbowAngle <= 150) {
            feedback = "Curl Up";
            color = "#ffcc00";
        }
        if (elbowAngle < 45) {
            feedback = "Perfect Form!";
            color = "#00ff88";
            updateAccuracy(true);
            if (state.bicep_curl === "down") state.bicep_curl = "up";
        }
        if (elbowAngle > 150 && state.bicep_curl === "up") {
            state.bicep_curl = "down";
            reps.bicep_curl++;
            repCountEl.innerText = reps.bicep_curl;
            feedback = "Rep Completed!";
            color = "#00f3ff";
        }
    }
    else if (currentExercise === 'lunge') {
        const hip = landmarks[24];
        const knee = landmarks[26];
        const ankle = landmarks[28];

        if (!hip || !knee || !ankle) return;

        let kneeAngle = calculateAngle(hip, knee, ankle);
        currentAngle = Math.round(kneeAngle);

        if (kneeAngle > 160) {
            state.lunge = "up";
            feedback = "Step Down";
            color = "#ffcc00";
        } else if (kneeAngle > 100 && kneeAngle <= 160) {
            if (state.lunge === "up") state.lunge = "down";
            feedback = "Go Lower";
            color = "#ffcc00";
        } else if (kneeAngle >= 70 && kneeAngle <= 100) {
            feedback = "Perfect Lunge!";
            color = "#00ff88";
            updateAccuracy(true);
            if (state.lunge === "down" || state.lunge === "up") state.lunge = "bottom";
        } else if (kneeAngle < 70) {
            feedback = "Too Low!";
            color = "#ff0055";
            updateAccuracy(false);
        }

        if (kneeAngle > 160 && state.lunge === "bottom") {
            state.lunge = "up";
            reps.lunge++;
            repCountEl.innerText = reps.lunge;
            feedback = "Rep Completed!";
            color = "#00f3ff";
        }
    }
    else if (currentExercise === 'plank') {
        const shoulder = landmarks[12];
        const hip = landmarks[24];
        const ankle = landmarks[28];

        if (!shoulder || !hip || !ankle) return;

        let bodyAngle = calculateAngle(shoulder, hip, ankle);
        currentAngle = Math.round(bodyAngle);

        if (bodyAngle >= 165) {
            feedback = "Perfect Plank!";
            color = "#00ff88";
            updateAccuracy(true);
            
            // For planks, reps could just increment slowly while holding perfect form
            // but we'll stick to basic state feedback for now.
            if (!state.plank) {
                state.plank = true;
                reps.plank++;
                repCountEl.innerText = reps.plank;
            }
        } else {
            feedback = "Keep Body Straight!";
            color = "#ff0055";
            updateAccuracy(false);
            state.plank = false;
        }
    }

    setStatus(feedback, color);
    angleTextEl.innerText = `Angle: ${currentAngle}°`;
    currentFeedbackColor = color;
    speak(feedback); // Voice Coach feedback
}

function onResults(results) {
    window.latestPoseResults = results;
}

// Dedicated rendering loop for the camera feed
function renderLoop() {
    // Sync dimensions
    if (videoElement.videoWidth > 0 && (canvasElement.width !== videoElement.videoWidth)) {
        canvasElement.width = videoElement.videoWidth;
        canvasElement.height = videoElement.videoHeight;
        console.log("Canvas resized to:", canvasElement.width, "x", canvasElement.height);
    }

    canvasCtx.save();
    
    // Clear background
    canvasCtx.fillStyle = "#000";
    canvasCtx.fillRect(0, 0, canvasElement.width, canvasElement.height);
    
    // Mirror the canvas
    canvasCtx.translate(canvasElement.width, 0);
    canvasCtx.scale(-1, 1);
    
    // 1. Draw the raw camera feed
    if (videoElement.readyState >= 2) {
        canvasCtx.drawImage(videoElement, 0, 0, canvasElement.width, canvasElement.height);
    } else {
        // Draw a placeholder if loading
        canvasCtx.fillStyle = "rgba(0, 243, 255, 0.1)";
        canvasCtx.fillRect(0, 0, canvasElement.width, canvasElement.height);
    }

    // 2. Draw the skeleton
    const results = window.latestPoseResults;
    if (results && results.poseLandmarks) {
        drawConnectors(canvasCtx, results.poseLandmarks, POSE_CONNECTIONS,
                       {color: currentFeedbackColor, lineWidth: 6});
        drawLandmarks(canvasCtx, results.poseLandmarks,
                       {color: '#ffffff', lineWidth: 2, radius: 4});
                       
        analyzePosture(results.poseLandmarks);
        setStatus("AI ACTIVE", "#00ff88");
    } else if (videoElement.readyState >= 2) {
        setStatus("Step into the frame", "#ffcc00");
    }
    
    canvasCtx.restore();
    window.requestAnimationFrame(renderLoop);
}

// Start the loop immediately
window.requestAnimationFrame(renderLoop);

const pose = new Pose({locateFile: (file) => {
    return `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`;
}});

pose.setOptions({
    modelComplexity: 1,
    smoothLandmarks: true,
    enableSegmentation: false,
    smoothSegmentation: false,
    minDetectionConfidence: 0.5,
    minTrackingConfidence: 0.5
});

pose.onResults(onResults);

// Standard WebRTC Camera Initialization
const startCameraBtn = document.getElementById('start-camera-btn');
const cameraOverlay = document.getElementById('camera-overlay');

if (loaderStatus) loaderStatus.innerText = "WAITING FOR USER INTERACTION...";
if (loaderProgress) loaderProgress.style.width = "75%";

// The loader will hold for 3 seconds before hiding, as requested to "make it a bit slow"
setTimeout(() => {
    if (loaderContainer) {
        loaderContainer.style.opacity = '0';
        setTimeout(() => {
            loaderContainer.style.display = 'none';
        }, 1500);
    }
}, 3000);

startCameraBtn.addEventListener('click', async () => {
    startCameraBtn.innerText = "CONNECTING...";
    setStatus("Opening camera...", "#ffcc00");

    function activateStream(stream) {
        videoElement.srcObject = stream;
        videoElement.onloadedmetadata = () => {
            videoElement.play().then(() => {
                console.log("CAMERA LIVE:", stream.getVideoTracks()[0].label);
                setStatus("Camera Active", "#00ff88");
                startWorkoutTimer();
                if (loaderProgress) loaderProgress.style.width = "100%";
                cameraOverlay.style.opacity = '0';
                setTimeout(() => { cameraOverlay.style.display = 'none'; }, 500);
            });
        };
        // AI loop
        (async function aiLoop() {
            if (videoElement.readyState >= 2 && !videoElement.paused) {
                try { await pose.send({image: videoElement}); } catch(e) {}
            }
            requestAnimationFrame(aiLoop);
        })();
    }

    try {
        // Step 1: Get ANY camera stream (this is the fastest way)
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        const gotLabel = stream.getVideoTracks()[0].label.toLowerCase();
        console.log("Initial camera:", gotLabel);

        // Step 2: Check if we got the fake EShare camera
        if (gotLabel.includes('eshare') || gotLabel.includes('virtual')) {
            console.log("EShare detected! Switching to real camera...");
            setStatus("Switching to HP camera...", "#00f3ff");
            
            // Keep stream alive so we can enumerate with labels
            const devices = await navigator.mediaDevices.enumerateDevices();
            const cams = devices.filter(d => d.kind === 'videoinput');
            
            // Find any camera that is NOT EShare
            const realCam = cams.find(d => {
                const l = d.label.toLowerCase();
                return l && !l.includes('eshare') && !l.includes('virtual');
            });

            // Release the EShare stream
            stream.getTracks().forEach(t => t.stop());

            if (realCam) {
                console.log("Found real camera:", realCam.label);
                const realStream = await navigator.mediaDevices.getUserMedia({
                    video: { deviceId: { exact: realCam.deviceId } }
                });
                activateStream(realStream);
            } else {
                // No real camera found, use EShare anyway
                const fallback = await navigator.mediaDevices.getUserMedia({ video: true });
                activateStream(fallback);
            }
        } else {
            // We got the real camera on the first try!
            activateStream(stream);
        }

    } catch (err) {
        console.error("Camera failed:", err);
        startCameraBtn.innerText = "RETRY";
        setStatus("ERROR: " + (err.message || err.name), "#ff0055");
    }
});

