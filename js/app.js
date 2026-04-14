/**
 * Vision Sign – Main Application
 * Real-Time AI Sign Language Translator
 * ============================================================
 */

// ============================================================
// Configuration
// ============================================================
const CONFIG = {
    API_BASE: 'php',
    AI_SERVER: 'http://localhost:5000',
    MEDIAPIPE_CDN: 'https://cdn.jsdelivr.net/npm/@mediapipe/hands',
    DETECTION_INTERVAL: 100, // ms between detections
    CONFIDENCE_THRESHOLD: 0.5,
    SENTENCE_STABILITY: 3,
};

// ============================================================
// State Management
// ============================================================
const state = {
    currentPage: 'home',
    user: null,
    token: null,
    theme: localStorage.getItem('vs_theme') || 'dark',
    cameraActive: false,
    camera2Active: false,
    currentPrediction: null,
    sentence: [],
    detectionLog: [],
    lastSign: '',
    repeatCount: 0,
    hands: null,
    camera: null,
    camera2: null,
    hands2: null,
    signToTextBuffer: '',
    fps: 0,
    frameCount: 0,
    lastFpsTime: Date.now(),
};

// ============================================================
// Initialization
// ============================================================
document.addEventListener('DOMContentLoaded', () => {
    initApp();
});

function initApp() {
    // Apply saved theme
    applyTheme(state.theme);

    // Check for saved auth
    const savedToken = localStorage.getItem('vs_token');
    const savedUser = localStorage.getItem('vs_user');
    if (savedToken && savedUser) {
        state.token = savedToken;
        state.user = JSON.parse(savedUser);
        updateAuthUI();
    }

    // Check URL hash for navigation
    const hash = window.location.hash.replace('#/', '').replace('#', '');
    if (hash) {
        // Check for OAuth callback
        if (hash.startsWith('auth-callback')) {
            const params = new URLSearchParams(hash.split('?')[1]);
            const token = params.get('token');
            const name = params.get('name');
            if (token) {
                state.token = token;
                state.user = { name: name || 'User' };
                localStorage.setItem('vs_token', token);
                localStorage.setItem('vs_user', JSON.stringify(state.user));
                updateAuthUI();
                fetchUserProfile();
                showToast('Welcome back, ' + (name || 'User') + '!', 'success');
                navigateTo('dashboard');
            }
        } else {
            navigateTo(hash || 'home');
        }
    }

    // Setup scroll animations
    setupScrollAnimations();

    // Setup navbar scroll effect
    setupNavbarScroll();

    // Init 3D avatar
    init3DAvatar();

    // Hide loading screen
    setTimeout(() => {
        document.getElementById('loadingOverlay').classList.add('hidden');
    }, 800);
}

// ============================================================
// Navigation (SPA Router)
// ============================================================
function navigateTo(page) {
    // Auth-protected pages
    const protectedPages = ['dashboard', 'settings'];
    if (protectedPages.includes(page) && !state.token) {
        showToast('Please sign in to access this page', 'warning');
        page = 'login';
    }

    // Hide all pages
    document.querySelectorAll('.page').forEach(p => p.classList.remove('active'));

    // Show target page
    const targetPage = document.getElementById(`page-${page}`);
    if (targetPage) {
        targetPage.classList.add('active');
    } else {
        document.getElementById('page-home').classList.add('active');
        page = 'home';
    }

    // Update nav links
    document.querySelectorAll('.nav-links a').forEach(link => {
        link.classList.toggle('active', link.dataset.page === page);
    });

    // Update URL hash
    window.location.hash = page === 'home' ? '' : page;
    state.currentPage = page;

    // Close mobile menu
    document.getElementById('navLinks').classList.remove('open');

    // Scroll to top
    window.scrollTo({ top: 0, behavior: 'smooth' });

    // Page-specific init
    if (page === 'dashboard') loadDashboard();
    if (page === 'translator' || page === 'sign-to-text') initMediaPipe();

    // Show/hide footer
    const noFooterPages = ['login', 'register'];
    document.getElementById('mainFooter').style.display = noFooterPages.includes(page) ? 'none' : 'block';

    // Re-trigger scroll animations
    setTimeout(setupScrollAnimations, 100);
}

// ============================================================
// Theme Toggle
// ============================================================
function toggleTheme() {
    state.theme = state.theme === 'dark' ? 'light' : 'dark';
    applyTheme(state.theme);
    localStorage.setItem('vs_theme', state.theme);
}

function applyTheme(theme) {
    document.documentElement.setAttribute('data-theme', theme);
    const toggle = document.getElementById('themeToggle');
    if (toggle) toggle.textContent = theme === 'dark' ? '🌙' : '☀️';
    const darkModeCheckbox = document.getElementById('settingDarkMode');
    if (darkModeCheckbox) darkModeCheckbox.checked = theme === 'dark';
}

// ============================================================
// Mobile Menu
// ============================================================
function toggleMobileMenu() {
    document.getElementById('navLinks').classList.toggle('open');
}

// ============================================================
// Navbar Scroll Effect
// ============================================================
function setupNavbarScroll() {
    window.addEventListener('scroll', () => {
        const navbar = document.getElementById('navbar');
        navbar.classList.toggle('scrolled', window.scrollY > 50);
    });
}

// ============================================================
// Scroll Animations
// ============================================================
function setupScrollAnimations() {
    const observer = new IntersectionObserver((entries) => {
        entries.forEach(entry => {
            if (entry.isIntersecting) {
                entry.target.classList.add('visible');
            }
        });
    }, { threshold: 0.1 });

    document.querySelectorAll('.animate-on-scroll').forEach(el => {
        observer.observe(el);
    });
}

// ============================================================
// Toast Notifications
// ============================================================
function showToast(message, type = 'info') {
    const container = document.getElementById('toastContainer');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    const icons = { success: '✅', error: '❌', warning: '⚠️', info: 'ℹ️' };
    toast.innerHTML = `<span>${icons[type] || 'ℹ️'}</span><span>${message}</span>`;

    container.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'slideInRight 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 4000);
}

// ============================================================
// Authentication
// ============================================================
async function handleLogin(e) {
    e.preventDefault();
    const email = document.getElementById('loginEmail').value;
    const password = document.getElementById('loginPassword').value;

    try {
        const res = await apiCall('auth/login.php', 'POST', { email, password });
        if (res.success) {
            state.token = res.data.token;
            state.user = res.data.user;
            localStorage.setItem('vs_token', res.data.token);
            localStorage.setItem('vs_user', JSON.stringify(res.data.user));
            updateAuthUI();
            showToast('Welcome back, ' + res.data.user.name + '!', 'success');
            navigateTo('dashboard');
        } else {
            showToast(res.message, 'error');
        }
    } catch (err) {
        showToast('Login failed. Please try again.', 'error');
    }
}

async function handleRegister(e) {
    e.preventDefault();
    const name = document.getElementById('regName').value;
    const email = document.getElementById('regEmail').value;
    const password = document.getElementById('regPassword').value;

    try {
        const res = await apiCall('auth/register.php', 'POST', { name, email, password });
        if (res.success) {
            state.token = res.data.token;
            state.user = res.data.user;
            localStorage.setItem('vs_token', res.data.token);
            localStorage.setItem('vs_user', JSON.stringify(res.data.user));
            updateAuthUI();
            showToast('Account created! Welcome, ' + name + '!', 'success');
            navigateTo('dashboard');
        } else {
            showToast(res.message, 'error');
        }
    } catch (err) {
        showToast('Registration failed. Please try again.', 'error');
    }
}

function loginWithGoogle() {
    window.location.href = CONFIG.API_BASE + '/auth/google_callback.php';
}

function loginWithGithub() {
    window.location.href = CONFIG.API_BASE + '/auth/github_callback.php';
}

function logout() {
    state.token = null;
    state.user = null;
    localStorage.removeItem('vs_token');
    localStorage.removeItem('vs_user');
    updateAuthUI();
    showToast('Signed out successfully', 'info');
    navigateTo('home');
}

function updateAuthUI() {
    const authDiv = document.getElementById('navAuth');
    if (state.user && state.token) {
        const avatar = state.user.avatar || '';
        const initial = (state.user.name || 'U')[0].toUpperCase();
        authDiv.innerHTML = `
            <div style="display:flex;align-items:center;gap:var(--space-sm);position:relative;">
                <button class="btn btn-ghost btn-sm" onclick="navigateTo('dashboard')">
                    <span style="width:28px;height:28px;border-radius:50%;background:var(--gradient-primary);display:inline-flex;align-items:center;justify-content:center;color:white;font-size:0.8rem;font-weight:700;">${avatar ? `<img src="${avatar}" style="width:100%;height:100%;border-radius:50%;">` : initial}</span>
                    ${state.user.name ? state.user.name.split(' ')[0] : 'User'}
                </button>
                <button class="btn btn-ghost btn-sm" onclick="logout()" title="Sign out">🚪</button>
            </div>
        `;
    } else {
        authDiv.innerHTML = `<a href="#" class="btn btn-primary btn-sm" onclick="navigateTo('login')">Sign In</a>`;
    }
}

// ============================================================
// API Helper
// ============================================================
async function apiCall(endpoint, method = 'GET', data = null) {
    const options = {
        method,
        headers: {
            'Content-Type': 'application/json',
        },
    };

    if (state.token) {
        options.headers['Authorization'] = 'Bearer ' + state.token;
    }

    if (data && method !== 'GET') {
        options.body = JSON.stringify(data);
    }

    try {
        const response = await fetch(`${CONFIG.API_BASE}/${endpoint}`, options);
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        return { success: false, message: 'Network error. Please check your connection.' };
    }
}

async function aiCall(endpoint, data) {
    try {
        const response = await fetch(`${CONFIG.AI_SERVER}/${endpoint}`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(data),
        });
        return await response.json();
    } catch (error) {
        // Fallback: try PHP proxy
        return await apiCall(`routes/${endpoint.replace('/api/', '')}.php`, 'POST', data);
    }
}

// ============================================================
// MediaPipe Hand Detection
// ============================================================
let mediapiped = false;

async function initMediaPipe() {
    if (mediapiped) return;
    mediapiped = true;

    try {
        if (typeof Hands !== 'undefined') {
            state.hands = new Hands({
                locateFile: (file) => `${CONFIG.MEDIAPIPE_CDN}/${file}`,
            });

            state.hands.setOptions({
                maxNumHands: 1,
                modelComplexity: 1,
                minDetectionConfidence: 0.7,
                minTrackingConfidence: 0.5,
            });

            state.hands.onResults(onHandResults);
            console.log('✅ MediaPipe Hands initialized');
        }
    } catch (err) {
        console.warn('MediaPipe init error:', err);
    }
}

function onHandResults(results) {
    // Draw on canvas
    const canvas = document.getElementById('overlayCanvas');
    const ctx = canvas.getContext('2d');
    const video = document.getElementById('cameraVideo');

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;

    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (results.multiHandLandmarks && results.multiHandLandmarks.length > 0) {
        const landmarks = results.multiHandLandmarks[0];

        // Draw hand connections
        if (typeof drawConnectors !== 'undefined' && typeof HAND_CONNECTIONS !== 'undefined') {
            drawConnectors(ctx, landmarks, HAND_CONNECTIONS, { color: '#A29BFE', lineWidth: 2 });
        }

        // Draw landmarks
        if (typeof drawLandmarks !== 'undefined') {
            drawLandmarks(ctx, landmarks, { color: '#00CEC9', lineWidth: 1, radius: 3 });
        }

        // Convert landmarks to our format
        const landmarkData = landmarks.map(l => ({
            x: l.x,
            y: l.y,
            z: l.z || 0,
        }));

        // Predict sign
        predictSign(landmarkData);
    } else {
        document.getElementById('predictionSign').textContent = '—';
        document.getElementById('confidenceValue').textContent = '0%';
        document.getElementById('confidenceFill').style.width = '0%';
    }

    // FPS counter
    state.frameCount++;
    const now = Date.now();
    if (now - state.lastFpsTime >= 1000) {
        state.fps = state.frameCount;
        state.frameCount = 0;
        state.lastFpsTime = now;
        const fpsEl = document.getElementById('fpsDisplay');
        if (fpsEl) fpsEl.textContent = state.fps + ' FPS';
    }
}

// ============================================================
// Sign Prediction (Client-side with Python fallback)
// ============================================================
function predictSign(landmarks) {
    // Client-side prediction using geometric features
    const fingers = getFingerStates(landmarks);
    const fingerCount = fingers.reduce((a, b) => a + b, 0);

    let prediction = 'unknown';
    let confidence = 0;

    // Calculate distances
    const thumbIndex = distance(landmarks[4], landmarks[8]);
    const indexMiddle = distance(landmarks[8], landmarks[12]);
    const handOpenness = avgTipDistance(landmarks);

    // ---- Priority: Word gestures ----

    // Hello: All fingers extended
    if (fingerCount === 5 && handOpenness > 0.15) {
        prediction = 'Hello';
        confidence = 0.92;
    }
    // Love (ILY): Thumb + Index + Pinky
    else if (fingers[0] && fingers[1] && !fingers[2] && !fingers[3] && fingers[4]) {
        prediction = 'Love';
        confidence = 0.90;
    }
    // Yes: Fist
    else if (fingerCount === 0 && handOpenness < 0.08) {
        prediction = 'Yes';
        confidence = 0.75;
    }
    // L: Thumb + Index perpendicular
    else if (fingers[0] && fingers[1] && !fingers[2] && !fingers[3] && !fingers[4]) {
        prediction = 'L';
        confidence = 0.85;
    }
    // V / U: Index + Middle
    else if (!fingers[0] && fingers[1] && fingers[2] && !fingers[3] && !fingers[4]) {
        if (indexMiddle > 0.06) {
            prediction = 'V';
            confidence = 0.88;
        } else {
            prediction = 'U';
            confidence = 0.80;
        }
    }
    // W: Index + Middle + Ring
    else if (!fingers[0] && fingers[1] && fingers[2] && fingers[3] && !fingers[4]) {
        prediction = 'W';
        confidence = 0.85;
    }
    // B: 4 fingers up
    else if (!fingers[0] && fingers[1] && fingers[2] && fingers[3] && fingers[4]) {
        prediction = 'B';
        confidence = 0.85;
    }
    // D: Index only
    else if (!fingers[0] && fingers[1] && !fingers[2] && !fingers[3] && !fingers[4]) {
        prediction = 'D';
        confidence = 0.82;
    }
    // I: Pinky only
    else if (!fingers[0] && !fingers[1] && !fingers[2] && !fingers[3] && fingers[4]) {
        prediction = 'I';
        confidence = 0.82;
    }
    // Y: Thumb + Pinky
    else if (fingers[0] && !fingers[1] && !fingers[2] && !fingers[3] && fingers[4]) {
        prediction = 'Y';
        confidence = 0.85;
    }
    // K: Thumb + Index + Middle
    else if (fingers[0] && fingers[1] && fingers[2] && !fingers[3] && !fingers[4]) {
        prediction = 'K';
        confidence = 0.78;
    }
    // F: Thumb touches index, others up
    else if (fingers[0] && !fingers[1] && fingers[2] && fingers[3] && fingers[4]) {
        prediction = 'F';
        confidence = 0.80;
    }
    // Fist variations
    else if (fingerCount === 0) {
        prediction = 'S';
        confidence = 0.68;
    }
    // O: fingers curled, thumb-index close
    else if (fingerCount <= 1 && thumbIndex < 0.04) {
        prediction = 'O';
        confidence = 0.75;
    }
    // Default
    else {
        const map = { 0: 'S', 1: 'D', 2: 'V', 3: 'W', 4: 'B', 5: 'Hello' };
        prediction = map[fingerCount] || 'unknown';
        confidence = 0.50;
    }

    // Update UI
    if (confidence >= CONFIG.CONFIDENCE_THRESHOLD) {
        updatePredictionUI(prediction, confidence, fingers);
        updateSentenceBuilder(prediction, confidence);
    }
}

function getFingerStates(landmarks) {
    if (landmarks.length < 21) return [0, 0, 0, 0, 0];

    const fingers = [];

    // Thumb
    const wristX = landmarks[0].x;
    const thumbTipX = landmarks[4].x;
    const thumbIpX = landmarks[3].x;

    if (landmarks[5].x > wristX) {
        fingers.push(thumbTipX > thumbIpX ? 1 : 0);
    } else {
        fingers.push(thumbTipX < thumbIpX ? 1 : 0);
    }

    // Other fingers
    const tips = [8, 12, 16, 20];
    const pips = [6, 10, 14, 18];

    for (let i = 0; i < 4; i++) {
        fingers.push(landmarks[tips[i]].y < landmarks[pips[i]].y ? 1 : 0);
    }

    return fingers;
}

function distance(p1, p2) {
    return Math.sqrt(
        (p1.x - p2.x) ** 2 +
        (p1.y - p2.y) ** 2 +
        ((p1.z || 0) - (p2.z || 0)) ** 2
    );
}

function avgTipDistance(landmarks) {
    const palm = {
        x: (landmarks[0].x + landmarks[9].x) / 2,
        y: (landmarks[0].y + landmarks[9].y) / 2,
        z: ((landmarks[0].z || 0) + (landmarks[9].z || 0)) / 2,
    };

    const tips = [4, 8, 12, 16, 20];
    let total = 0;
    tips.forEach(i => total += distance(landmarks[i], palm));
    return total / tips.length;
}

// ============================================================
// Prediction UI Updates
// ============================================================
function updatePredictionUI(prediction, confidence, fingers) {
    const signEl = document.getElementById('predictionSign');
    const confValEl = document.getElementById('confidenceValue');
    const confFillEl = document.getElementById('confidenceFill');
    const fingerEl = document.getElementById('fingerStates');

    if (signEl) {
        signEl.textContent = prediction;
        signEl.style.transform = 'scale(1.1)';
        setTimeout(() => signEl.style.transform = 'scale(1)', 150);
    }

    const confPct = Math.round(confidence * 100);
    if (confValEl) confValEl.textContent = confPct + '%';
    if (confFillEl) confFillEl.style.width = confPct + '%';

    // Finger emojis
    if (fingerEl && fingers) {
        const names = ['Thumb', 'Index', 'Middle', 'Ring', 'Pinky'];
        fingerEl.innerHTML = fingers.map((f, i) =>
            `<span title="${names[i]}" style="opacity:${f ? 1 : 0.3}">${f ? '☝️' : '👎'}</span>`
        ).join('');
    }

    // Log
    addDetectionLog(prediction, confidence);
}

function addDetectionLog(prediction, confidence) {
    const logEl = document.getElementById('detectionLog');
    if (!logEl) return;

    const time = new Date().toLocaleTimeString();
    const confPct = Math.round(confidence * 100);
    const color = confidence > 0.8 ? 'var(--accent-green)' : confidence > 0.6 ? 'var(--accent-orange)' : 'var(--accent-red)';

    const entry = document.createElement('div');
    entry.style.cssText = `padding:4px 0;border-bottom:1px solid var(--border-color);display:flex;justify-content:space-between;`;
    entry.innerHTML = `
        <span>${time} — <strong>${prediction}</strong></span>
        <span style="color:${color}">${confPct}%</span>
    `;

    logEl.insertBefore(entry, logEl.firstChild);

    // Limit log entries
    while (logEl.children.length > 20) {
        logEl.removeChild(logEl.lastChild);
    }
}

// ============================================================
// Sentence Builder
// ============================================================
function updateSentenceBuilder(prediction, confidence) {
    if (confidence < CONFIG.CONFIDENCE_THRESHOLD) return;

    if (prediction === state.lastSign) {
        state.repeatCount++;
    } else {
        if (state.repeatCount >= CONFIG.SENTENCE_STABILITY && state.lastSign) {
            state.sentence.push(state.lastSign);
            updateSentenceDisplay();
        }
        state.lastSign = prediction;
        state.repeatCount = 1;
    }
}

function updateSentenceDisplay() {
    const sentenceEl = document.getElementById('sentenceText');
    if (!sentenceEl) return;

    if (state.sentence.length === 0) {
        sentenceEl.textContent = 'Start signing to form a sentence...';
        return;
    }

    // Build sentence from signs
    let words = [];
    let currentWord = '';

    state.sentence.forEach(sign => {
        if (sign.length === 1) {
            currentWord += sign;
        } else {
            if (currentWord) {
                words.push(currentWord.charAt(0).toUpperCase() + currentWord.slice(1).toLowerCase());
                currentWord = '';
            }
            words.push(sign);
        }
    });

    if (currentWord) {
        words.push(currentWord.charAt(0).toUpperCase() + currentWord.slice(1).toLowerCase());
    }

    const sentence = words.join(' ');
    sentenceEl.textContent = sentence;

    // Enable speak button
    document.getElementById('speakBtn').disabled = false;

    // Also update sign-to-text output if on that page
    const s2tOutput = document.getElementById('signToTextOutput');
    if (s2tOutput && state.currentPage === 'sign-to-text') {
        s2tOutput.innerHTML = `<span style="font-size:1.5rem;">${sentence}</span>`;
    }
}

function resetSentence() {
    state.sentence = [];
    state.lastSign = '';
    state.repeatCount = 0;
    updateSentenceDisplay();

    const logEl = document.getElementById('detectionLog');
    if (logEl) logEl.innerHTML = '';

    document.getElementById('predictionSign').textContent = '—';
    document.getElementById('confidenceValue').textContent = '0%';
    document.getElementById('confidenceFill').style.width = '0%';

    // Reset Python server sentence too
    fetch(CONFIG.AI_SERVER + '/api/detect-sign/reset', { method: 'POST' }).catch(() => {});

    showToast('Sentence cleared', 'info');
}

// ============================================================
// Camera Control
// ============================================================
async function toggleCamera() {
    const btn = document.getElementById('startCameraBtn');
    const video = document.getElementById('cameraVideo');
    const placeholder = document.getElementById('cameraPlaceholder');
    const indicator = document.getElementById('liveIndicator');

    if (state.cameraActive) {
        // Stop camera
        if (video.srcObject) {
            video.srcObject.getTracks().forEach(track => track.stop());
            video.srcObject = null;
        }
        state.cameraActive = false;
        btn.innerHTML = '🎥 Start Camera';
        btn.classList.remove('btn-danger');
        btn.classList.add('btn-primary');
        placeholder.style.display = 'block';
        video.style.display = 'none';
        indicator.style.background = 'var(--accent-red)';
        return;
    }

    try {
        const res = document.getElementById('settingCameraRes');
        const height = res ? parseInt(res.value) : 720;

        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: height * 4 / 3 }, height: { ideal: height }, facingMode: 'user' },
            audio: false,
        });

        video.srcObject = stream;
        video.style.display = 'block';
        placeholder.style.display = 'none';
        state.cameraActive = true;

        btn.innerHTML = '⏹️ Stop Camera';
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-danger');
        indicator.style.background = 'var(--accent-green)';

        // Start MediaPipe detection
        await initMediaPipe();

        if (state.hands && typeof Camera !== 'undefined') {
            state.camera = new Camera(video, {
                onFrame: async () => {
                    if (state.cameraActive && state.hands) {
                        await state.hands.send({ image: video });
                    }
                },
                width: height * 4 / 3,
                height: height,
            });
            state.camera.start();
        } else {
            // Fallback: manual frame processing
            processFrameLoop(video);
        }

        showToast('Camera started! Show your hand signs.', 'success');
    } catch (err) {
        console.error('Camera error:', err);
        showToast('Camera access denied. Please allow camera permissions.', 'error');
    }
}

function processFrameLoop(video) {
    if (!state.cameraActive) return;

    if (state.hands) {
        state.hands.send({ image: video });
    }

    setTimeout(() => processFrameLoop(video), CONFIG.DETECTION_INTERVAL);
}

// Camera 2 (Sign to Text page)
async function toggleCamera2() {
    const btn = document.getElementById('startCamera2Btn');
    const video = document.getElementById('cameraVideo2');
    const placeholder = document.getElementById('cameraPlaceholder2');

    if (state.camera2Active) {
        if (video.srcObject) {
            video.srcObject.getTracks().forEach(track => track.stop());
            video.srcObject = null;
        }
        state.camera2Active = false;
        btn.innerHTML = '🎥 Start Detection';
        placeholder.style.display = 'block';
        video.style.display = 'none';
        return;
    }

    try {
        const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: { ideal: 960 }, height: { ideal: 720 }, facingMode: 'user' },
            audio: false,
        });

        video.srcObject = stream;
        video.style.display = 'block';
        placeholder.style.display = 'none';
        state.camera2Active = true;
        btn.innerHTML = '⏹️ Stop Detection';

        await initMediaPipe();

        // Reuse the same hands instance
        if (state.hands) {
            const processFrame = () => {
                if (!state.camera2Active) return;
                state.hands.send({ image: video });
                requestAnimationFrame(processFrame);
            };
            processFrame();
        }

        showToast('Detection started!', 'success');
    } catch (err) {
        showToast('Camera access denied.', 'error');
    }
}

// ============================================================
// Text-to-Sign Conversion
// ============================================================
async function convertTextToSign() {
    const input = document.getElementById('textToSignInput');
    const text = input.value.trim();
    if (!text) {
        showToast('Please enter some text', 'warning');
        return;
    }

    const sequenceDisplay = document.getElementById('signSequenceDisplay');
    sequenceDisplay.innerHTML = '<div class="spinner" style="margin:0 auto;"></div>';

    // Try Python AI server first, then fallback to PHP
    let result;
    try {
        result = await aiCall('api/text-to-sign', { text });
    } catch (e) {
        result = await apiCall('routes/text_to_sign.php', 'POST', { text });
    }

    if (result && result.sign_sequence) {
        displaySignSequence(result.sign_sequence);
        animateSignSequence(result.sign_sequence);
    } else if (result && result.data && result.data.sign_sequence) {
        displaySignSequence(result.data.sign_sequence);
        animateSignSequence(result.data.sign_sequence);
    } else {
        // Client-side fallback
        const signs = clientSideTextToSign(text);
        displaySignSequence(signs);
        animateSignSequence(signs);
    }
}

function clientSideTextToSign(text) {
    const words = text.toLowerCase().split(/\s+/);
    const knownWords = ['hello', 'thank you', 'please', 'sorry', 'yes', 'no', 'help', 'love', 'good', 'bad'];
    const signs = [];

    words.forEach(word => {
        if (knownWords.includes(word)) {
            signs.push({ type: 'word', label: word.charAt(0).toUpperCase() + word.slice(1), duration: 1000 });
        } else {
            // Fingerspell
            word.toUpperCase().split('').forEach(letter => {
                if (/[A-Z]/.test(letter)) {
                    signs.push({ type: 'letter', label: letter, duration: 600 });
                }
            });
            signs.push({ type: 'pause', label: ' ', duration: 400 });
        }
    });

    return signs;
}

function displaySignSequence(sequence) {
    const display = document.getElementById('signSequenceDisplay');
    display.innerHTML = sequence.map(sign => {
        if (sign.type === 'pause') return '';
        const isWord = sign.type === 'word';
        return `<span class="badge ${isWord ? 'badge-sign' : 'badge-text'}" style="font-size:${isWord ? '1rem' : '0.85rem'};padding:8px 14px;">
            ${sign.label}
        </span>`;
    }).join('');
}

async function animateSignSequence(sequence) {
    const labelEl = document.getElementById('currentSignLabel');

    for (const sign of sequence) {
        if (sign.type === 'pause') {
            await sleep(sign.duration || 400);
            continue;
        }

        labelEl.textContent = sign.label;
        labelEl.style.transform = 'scale(1.2)';
        setTimeout(() => labelEl.style.transform = 'scale(1)', 200);

        // Update 3D avatar hand pose
        updateAvatarPose(sign);

        await sleep(sign.duration || 800);
    }

    labelEl.textContent = '✓ Complete';
}

function sleep(ms) {
    return new Promise(resolve => setTimeout(resolve, ms));
}

// ============================================================
// 3D Hand Avatar (Three.js)
// ============================================================
let scene, camera3d, renderer, handGroup;

function init3DAvatar() {
    const canvas = document.getElementById('avatarCanvas');
    if (!canvas || typeof THREE === 'undefined') return;

    scene = new THREE.Scene();
    scene.background = new THREE.Color(0x111128);

    camera3d = new THREE.PerspectiveCamera(50, 1, 0.1, 100);
    camera3d.position.set(0, 0, 5);

    renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    renderer.setSize(canvas.clientWidth, canvas.clientHeight);
    renderer.setPixelRatio(window.devicePixelRatio);

    // Lighting
    const ambient = new THREE.AmbientLight(0x404060, 0.6);
    scene.add(ambient);

    const directional = new THREE.DirectionalLight(0xffffff, 1.0);
    directional.position.set(5, 5, 5);
    scene.add(directional);

    const pointLight = new THREE.PointLight(0x6C5CE7, 0.8, 20);
    pointLight.position.set(-3, 3, 3);
    scene.add(pointLight);

    // Create simplified hand model
    handGroup = new THREE.Group();
    createHandModel(handGroup);
    scene.add(handGroup);

    // Grid helper
    const grid = new THREE.GridHelper(10, 10, 0x2a2a4a, 0x1a1a3e);
    grid.position.y = -2;
    scene.add(grid);

    // Animation loop
    function animate() {
        requestAnimationFrame(animate);
        if (handGroup) {
            handGroup.rotation.y += 0.003;
        }
        renderer.render(scene, camera3d);
    }
    animate();

    // Resize handler
    const observer = new ResizeObserver(() => {
        const container = document.getElementById('avatarContainer');
        if (container) {
            const w = container.clientWidth;
            const h = container.clientHeight;
            renderer.setSize(w, h);
            camera3d.aspect = w / h;
            camera3d.updateProjectionMatrix();
        }
    });
    observer.observe(document.getElementById('avatarContainer'));
}

function createHandModel(group) {
    const palmGeo = new THREE.BoxGeometry(1, 0.15, 1.2);
    const palmMat = new THREE.MeshPhongMaterial({
        color: 0xE8B89D,
        shininess: 30,
    });
    const palm = new THREE.Mesh(palmGeo, palmMat);
    palm.name = 'palm';
    group.add(palm);

    // Fingers
    const fingerPositions = [
        { name: 'thumb', x: -0.55, z: -0.3, angle: -0.5, length: 0.6 },
        { name: 'index', x: -0.35, z: -0.65, angle: 0, length: 0.75 },
        { name: 'middle', x: -0.1, z: -0.68, angle: 0, length: 0.8 },
        { name: 'ring', x: 0.15, z: -0.65, angle: 0, length: 0.72 },
        { name: 'pinky', x: 0.4, z: -0.58, angle: 0, length: 0.6 },
    ];

    fingerPositions.forEach(fp => {
        const fingerGroup = new THREE.Group();
        fingerGroup.position.set(fp.x, 0, fp.z);
        fingerGroup.rotation.x = fp.angle;

        // Two segments
        for (let i = 0; i < 2; i++) {
            const segLen = fp.length / 2;
            const segGeo = new THREE.CylinderGeometry(0.06, 0.07, segLen, 8);
            const segMat = new THREE.MeshPhongMaterial({ color: 0xE8B89D, shininess: 30 });
            const seg = new THREE.Mesh(segGeo, segMat);
            seg.position.y = segLen / 2 + i * segLen;
            seg.name = `${fp.name}_seg${i}`;
            fingerGroup.add(seg);

            // Joint sphere
            const jointGeo = new THREE.SphereGeometry(0.065, 8, 8);
            const jointMat = new THREE.MeshPhongMaterial({ color: 0xD4A574 });
            const joint = new THREE.Mesh(jointGeo, jointMat);
            joint.position.y = i * segLen;
            fingerGroup.add(joint);
        }

        // Fingertip
        const tipGeo = new THREE.SphereGeometry(0.06, 8, 8);
        const tipMat = new THREE.MeshPhongMaterial({ color: 0xF5C0A0 });
        const tip = new THREE.Mesh(tipGeo, tipMat);
        tip.position.y = fp.length;
        tip.name = `${fp.name}_tip`;
        fingerGroup.add(tip);

        fingerGroup.name = fp.name;
        group.add(fingerGroup);
    });

    // Wrist
    const wristGeo = new THREE.CylinderGeometry(0.35, 0.4, 0.5, 12);
    const wristMat = new THREE.MeshPhongMaterial({ color: 0xD0A080 });
    const wrist = new THREE.Mesh(wristGeo, wristMat);
    wrist.position.set(0, 0, 0.85);
    wrist.name = 'wrist';
    group.add(wrist);

    // Position hand
    group.rotation.x = -Math.PI / 4;
    group.position.y = -0.5;
}

function updateAvatarPose(sign) {
    if (!handGroup) return;

    const fingers = ['thumb', 'index', 'middle', 'ring', 'pinky'];
    const fingerStates = getFingerStatesForSign(sign.label);

    fingers.forEach((name, i) => {
        const finger = handGroup.getObjectByName(name);
        if (finger) {
            const isUp = fingerStates[i];
            const targetRotX = isUp ? 0 : Math.PI / 2;

            // Animate
            animateRotation(finger, targetRotX);
        }
    });
}

function getFingerStatesForSign(signLabel) {
    const map = {
        'A': [0, 0, 0, 0, 0],
        'B': [0, 1, 1, 1, 1],
        'C': [1, 1, 0, 0, 0],
        'D': [0, 1, 0, 0, 0],
        'E': [0, 0, 0, 0, 0],
        'F': [1, 0, 1, 1, 1],
        'G': [1, 1, 0, 0, 0],
        'H': [0, 1, 1, 0, 0],
        'I': [0, 0, 0, 0, 1],
        'J': [0, 0, 0, 0, 1],
        'K': [1, 1, 1, 0, 0],
        'L': [1, 1, 0, 0, 0],
        'M': [0, 0, 0, 0, 0],
        'N': [0, 0, 0, 0, 0],
        'O': [0, 0, 0, 0, 0],
        'P': [1, 1, 1, 0, 0],
        'Q': [1, 1, 0, 0, 0],
        'R': [0, 1, 1, 0, 0],
        'S': [0, 0, 0, 0, 0],
        'T': [0, 0, 0, 0, 0],
        'U': [0, 1, 1, 0, 0],
        'V': [0, 1, 1, 0, 0],
        'W': [0, 1, 1, 1, 0],
        'X': [0, 1, 0, 0, 0],
        'Y': [1, 0, 0, 0, 1],
        'Z': [0, 1, 0, 0, 0],
        'Hello': [1, 1, 1, 1, 1],
        'Thank You': [1, 1, 1, 1, 1],
        'Yes': [0, 0, 0, 0, 0],
        'No': [1, 1, 0, 0, 0],
        'Love': [1, 1, 0, 0, 1],
        'Good': [1, 1, 1, 1, 1],
        'Bad': [1, 1, 1, 1, 1],
        'Help': [0, 0, 0, 0, 0],
        'Sorry': [0, 0, 0, 0, 0],
        'Please': [1, 1, 1, 1, 1],
    };

    return map[signLabel] || [1, 1, 1, 1, 1];
}

function animateRotation(object, targetX) {
    const startX = object.rotation.x;
    const diff = targetX - startX;
    let progress = 0;

    function step() {
        progress += 0.1;
        if (progress > 1) progress = 1;
        const eased = 1 - Math.pow(1 - progress, 3); // ease out cubic
        object.rotation.x = startX + diff * eased;
        if (progress < 1) requestAnimationFrame(step);
    }
    step();
}

// ============================================================
// Speech (TTS & STT)
// ============================================================
function speakSentence() {
    const text = document.getElementById('sentenceText').textContent;
    if (!text || text.startsWith('Start signing')) return;
    speak(text);
}

function speakSignText() {
    const el = document.getElementById('signToTextOutput');
    if (!el) return;
    speak(el.innerText);
}

function speak(text) {
    if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel();
        const utterance = new SpeechSynthesisUtterance(text);
        utterance.rate = 0.9;
        utterance.pitch = 1;
        utterance.lang = 'en-US';

        // Try to find a good English voice
        const voices = window.speechSynthesis.getVoices();
        const preferred = voices.find(v => v.name.includes('Google') && v.lang.startsWith('en'))
            || voices.find(v => v.lang.startsWith('en'));
        if (preferred) utterance.voice = preferred;

        window.speechSynthesis.speak(utterance);
        showToast('Speaking: "' + text.substring(0, 40) + '..."', 'info');
    } else {
        showToast('Speech synthesis not supported in this browser', 'error');
    }
}

function startSpeechToText() {
    if (!('webkitSpeechRecognition' in window || 'SpeechRecognition' in window)) {
        showToast('Speech recognition not supported. Try Chrome.', 'error');
        return;
    }

    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    const recognition = new SpeechRecognition();
    recognition.lang = 'en-US';
    recognition.continuous = false;
    recognition.interimResults = false;

    showToast('🎤 Listening... Speak now.', 'info');

    recognition.onresult = (event) => {
        const transcript = event.results[0][0].transcript;
        document.getElementById('textToSignInput').value = transcript;
        showToast('Heard: "' + transcript + '"', 'success');
        convertTextToSign();
    };

    recognition.onerror = (event) => {
        showToast('Speech recognition error: ' + event.error, 'error');
    };

    recognition.start();
}

// ============================================================
// Sign to Text Helpers
// ============================================================
function copySignText() {
    const el = document.getElementById('signToTextOutput');
    if (el) {
        navigator.clipboard.writeText(el.innerText);
        showToast('Copied to clipboard!', 'success');
    }
}

function clearSignText() {
    const el = document.getElementById('signToTextOutput');
    if (el) el.innerHTML = '<span style="color:var(--text-muted);">Waiting for signs...</span>';
    resetSentence();
}

// ============================================================
// Dashboard
// ============================================================
async function loadDashboard() {
    if (!state.user) return;

    document.getElementById('dashboardUserName').textContent = state.user.name || 'User';

    // Try to load stats from server
    try {
        const res = await apiCall('routes/user.php?action=stats');
        if (res.success && res.data) {
            document.getElementById('statTotal').textContent = res.data.total_translations || 0;
            document.getElementById('statToday').textContent = res.data.today_translations || 0;
            document.getElementById('statConfidence').textContent = (res.data.avg_confidence || 0) + '%';
        }
    } catch (e) {
        // Use local data
        document.getElementById('statTotal').textContent = state.detectionLog.length;
    }

    document.getElementById('statPlan').textContent = (state.user.plan || 'Free').charAt(0).toUpperCase() + (state.user.plan || 'free').slice(1);

    // Load history
    try {
        const histRes = await apiCall('routes/history.php');
        if (histRes.success && histRes.data && histRes.data.entries) {
            displayHistoryTable(histRes.data.entries);
        }
    } catch (e) { /* use local state */ }
}

function displayHistoryTable(entries) {
    const tbody = document.getElementById('historyTableBody');
    if (!entries || entries.length === 0) {
        tbody.innerHTML = `<tr><td colspan="4" style="text-align:center;color:var(--text-muted);padding:var(--space-2xl);">No history yet.</td></tr>`;
        return;
    }

    tbody.innerHTML = entries.map(e => `
        <tr>
            <td>${escapeHtml(e.input_data).substring(0, 50)}</td>
            <td>${escapeHtml(e.output_data).substring(0, 50)}</td>
            <td><span class="badge badge-${e.input_type}">${e.input_type}</span> → <span class="badge badge-${e.output_type}">${e.output_type}</span></td>
            <td>${new Date(e.created_at).toLocaleString()}</td>
        </tr>
    `).join('');
}

async function clearHistory() {
    if (!confirm('Clear all translation history?')) return;
    try {
        await apiCall('routes/history.php?action=clear', 'POST');
        showToast('History cleared', 'success');
        loadDashboard();
    } catch (e) {
        showToast('Failed to clear history', 'error');
    }
}

// ============================================================
// User Profile
// ============================================================
async function fetchUserProfile() {
    if (!state.token) return;
    try {
        const res = await apiCall('routes/user.php');
        if (res.success && res.data) {
            state.user = { ...state.user, ...res.data };
            localStorage.setItem('vs_user', JSON.stringify(state.user));
            updateAuthUI();
        }
    } catch (e) { }
}

// ============================================================
// Subscription
// ============================================================
async function subscribe(plan) {
    if (!state.token) {
        showToast('Please sign in to subscribe', 'warning');
        navigateTo('login');
        return;
    }

    if (plan === 'ngo_special') {
        navigateTo('contact');
        showToast('Please contact us for NGO/Govt special pricing', 'info');
        return;
    }

    try {
        const res = await apiCall('routes/subscribe.php', 'POST', { plan });
        if (res.success) {
            showToast(`Upgraded to ${plan} plan!`, 'success');
            state.user.plan = plan;
            localStorage.setItem('vs_user', JSON.stringify(state.user));
        } else {
            showToast(res.message, 'error');
        }
    } catch (e) {
        showToast('Subscription failed. Please try again.', 'error');
    }
}

// ============================================================
// Contact Form
// ============================================================
async function handleContact(e) {
    e.preventDefault();

    const data = {
        name: document.getElementById('contactName').value,
        email: document.getElementById('contactEmail').value,
        subject: document.getElementById('contactSubject').value,
        message: document.getElementById('contactMessage').value,
    };

    try {
        const res = await apiCall('routes/contact.php', 'POST', data);
        if (res.success) {
            showToast(res.message, 'success');
            document.getElementById('contactForm').reset();
        } else {
            showToast(res.message, 'error');
        }
    } catch (e) {
        showToast('Message sent! (Demo mode)', 'success');
        document.getElementById('contactForm').reset();
    }
}

// ============================================================
// Settings
// ============================================================
function showSettingsTab(tab) {
    const content = document.getElementById('settingsContent');
    const navItems = document.querySelectorAll('.settings-nav li');
    navItems.forEach(li => li.classList.remove('active'));
    event.target.classList.add('active');

    const tabs = {
        general: `
            <h3>🎨 Appearance</h3>
            <div class="setting-row">
                <div class="setting-info"><h4>Dark Mode</h4><p>Toggle between dark and light themes</p></div>
                <label class="toggle-switch">
                    <input type="checkbox" ${state.theme === 'dark' ? 'checked' : ''} onchange="toggleTheme()">
                    <span class="toggle-slider"></span>
                </label>
            </div>
            <div class="setting-row">
                <div class="setting-info"><h4>Auto-speak Predictions</h4><p>Speak detected signs aloud</p></div>
                <label class="toggle-switch"><input type="checkbox"><span class="toggle-slider"></span></label>
            </div>
            <div class="setting-row" style="border-bottom:none;">
                <div class="setting-info"><h4>Camera Resolution</h4><p>Higher = better accuracy, lower FPS</p></div>
                <select class="form-input" style="width:auto;"><option>480p</option><option selected>720p</option><option>1080p</option></select>
            </div>
        `,
        account: `
            <h3>👤 Account</h3>
            <div class="setting-row">
                <div class="setting-info"><h4>Name</h4><p>${state.user?.name || 'Not set'}</p></div>
                <button class="btn btn-secondary btn-sm">Edit</button>
            </div>
            <div class="setting-row">
                <div class="setting-info"><h4>Email</h4><p>${state.user?.email || 'Not set'}</p></div>
                <span class="badge badge-sign">Verified</span>
            </div>
            <div class="setting-row">
                <div class="setting-info"><h4>Plan</h4><p>${(state.user?.plan || 'Free').charAt(0).toUpperCase() + (state.user?.plan || 'free').slice(1)}</p></div>
                <button class="btn btn-primary btn-sm" onclick="navigateTo('pricing')">Upgrade</button>
            </div>
            <div class="setting-row" style="border-bottom:none;">
                <div class="setting-info"><h4>Delete Account</h4><p>Permanently delete your account and data</p></div>
                <button class="btn btn-danger btn-sm">Delete</button>
            </div>
        `,
        ai: `
            <h3>🧠 AI Settings</h3>
            <div class="setting-row">
                <div class="setting-info"><h4>Detection Sensitivity</h4><p>Minimum confidence threshold for predictions</p></div>
                <select class="form-input" style="width:auto;"><option>Low (30%)</option><option selected>Medium (50%)</option><option>High (70%)</option></select>
            </div>
            <div class="setting-row">
                <div class="setting-info"><h4>Sign Stability</h4><p>Frames needed to confirm a sign</p></div>
                <select class="form-input" style="width:auto;"><option>Fast (2)</option><option selected>Normal (3)</option><option>Accurate (5)</option></select>
            </div>
            <div class="setting-row" style="border-bottom:none;">
                <div class="setting-info"><h4>AI Model</h4><p>Select the AI model for sign detection</p></div>
                <select class="form-input" style="width:auto;"><option selected>Rule-based v1.0</option><option disabled>Neural Net v2.0 (Premium)</option></select>
            </div>
        `,
        privacy: `
            <h3>🔒 Privacy</h3>
            <div class="setting-row">
                <div class="setting-info"><h4>Save History</h4><p>Store your translation history in the cloud</p></div>
                <label class="toggle-switch"><input type="checkbox" checked><span class="toggle-slider"></span></label>
            </div>
            <div class="setting-row">
                <div class="setting-info"><h4>Send Anonymous Usage Data</h4><p>Help us improve the AI model</p></div>
                <label class="toggle-switch"><input type="checkbox"><span class="toggle-slider"></span></label>
            </div>
            <div class="setting-row" style="border-bottom:none;">
                <div class="setting-info"><h4>Clear All Data</h4><p>Remove all your data from our servers</p></div>
                <button class="btn btn-danger btn-sm" onclick="clearHistory()">Clear Data</button>
            </div>
        `,
    };

    content.innerHTML = tabs[tab] || tabs.general;
}

// ============================================================
// Utility Functions
// ============================================================
function escapeHtml(text) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(text || ''));
    return div.innerHTML;
}

// ============================================================
// Hash-based navigation
// ============================================================
window.addEventListener('hashchange', () => {
    const hash = window.location.hash.replace('#/', '').replace('#', '');
    if (hash && hash !== state.currentPage) {
        navigateTo(hash);
    }
});

// ============================================================
// Service Worker for offline support
// ============================================================
if ('serviceWorker' in navigator) {
    window.addEventListener('load', () => {
        // We could register a service worker here for offline support
        // navigator.serviceWorker.register('/sw.js');
    });
}
