const WS_URL = "ws://localhost:8001/slr/ws";
let ws;
let lastFrameTime = performance.now();
let fpsCount = 0;

// DOM Elements
const connDot      = document.getElementById('connection-dot');
const connStatus   = document.getElementById('connection-status');
const videoFeed    = document.getElementById('video-feed');
const fpsCounter   = document.getElementById('fps-counter');

const liveChar     = document.getElementById('live-char');
const predProgress = document.getElementById('pred-progress');

const bigLetter    = document.getElementById('big-letter');
const confVal      = document.getElementById('conf-val');
const confBar      = document.getElementById('conf-bar');

const wordBox      = document.getElementById('word-box');
const sentenceBox  = document.getElementById('sentence-box');
const btnClear     = document.getElementById('btn-clear');

// ═══════════════════════════════════════════════════════════════
// ASL Reference Chart – SVG hand sign data
// Each entry: { label, svgPath (viewBox 0 0 60 60) }
// Paths are stylized silhouettes matching standard ASL alphabet.
// ═══════════════════════════════════════════════════════════════
const ASL_SIGNS = {
  // A – fist with thumb resting on side
  'A': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="22" width="28" height="22" rx="6"/>
    <line x1="16" y1="30" x2="10" y2="28"/><line x1="10" y1="28" x2="10" y2="35"/>
    <line x1="10" y1="35" x2="16" y2="35"/>
  </g>`,
  // B – flat hand, four fingers up, thumb folded
  'B': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="20" y="10" width="6"  height="26" rx="3"/>
    <rect x="27" y="10" width="6"  height="26" rx="3"/>
    <rect x="34" y="10" width="6"  height="26" rx="3"/>
    <rect x="13" y="12" width="6"  height="24" rx="3"/>
    <rect x="12" y="36" width="36" height="12" rx="5"/>
    <line x1="18" y1="36" x2="18" y2="44"/>
  </g>`,
  // C – curved C shape
  'C': `<g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round">
    <path d="M42 16 Q14 16 14 30 Q14 44 42 44"/>
  </g>`,
  // D – index up, others curl, thumb touches middle
  'D': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <line x1="28" y1="8" x2="28" y2="32"/>
    <path d="M28 32 Q20 40 20 44"/>
    <path d="M28 32 Q36 36 38 40"/>
    <ellipse cx="30" cy="42" rx="12" ry="8"/>
    <line x1="22" y1="42" x2="28" y2="36"/>
  </g>`,
  // E – fingers curled downward, thumb tucks under
  'E': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <path d="M14 22 Q14 16 20 16 L40 16 Q46 16 46 22 L46 32 Q44 38 30 38 Q16 38 14 32 Z"/>
    <line x1="14" y1="28" x2="46" y2="28"/>
    <line x1="10" y1="30" x2="16" y2="30"/>
  </g>`,
  // F – index & thumb form circle, others extended
  'F': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <circle cx="22" cy="30" r="7"/>
    <line x1="30" y1="10" x2="30" y2="36"/>
    <line x1="36" y1="10" x2="36" y2="36"/>
    <line x1="42" y1="12" x2="42" y2="36"/>
    <rect x="12" y="36" width="36" height="10" rx="4"/>
  </g>`,
  // G – index points left, thumb parallel
  'G': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="26" width="28" height="8" rx="4"/>
    <rect x="14" y="34" width="28" height="8" rx="4"/>
    <line x1="14" y1="30" x2="6"  y2="30"/>
    <line x1="14" y1="38" x2="6"  y2="38"/>
  </g>`,
  // H – index & middle extended sideways
  'H': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="22" width="32" height="8" rx="4"/>
    <rect x="14" y="32" width="32" height="8" rx="4"/>
    <rect x="14" y="40" width="32" height="8" rx="4"/>
    <line x1="14" y1="26" x2="4"  y2="26"/>
    <line x1="14" y1="36" x2="4"  y2="36"/>
  </g>`,
  // I – pinky extended, others curled
  'I': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="18" y="32" width="24" height="16" rx="5"/>
    <line x1="42" y1="32" x2="42" y2="10"/>
    <line x1="38" y1="10" x2="46" y2="10"/>
  </g>`,
  // J – pinky traces J shape
  'J': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="18" y="32" width="24" height="16" rx="5"/>
    <path d="M42 32 L42 20 Q42 8 30 10"/>
    <path d="M26 8 L30 12 L34 8"/>
  </g>`,
  // K – index up, middle angled, thumb between
  'K': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="32" width="28" height="16" rx="5"/>
    <line x1="24" y1="32" x2="24" y2="10"/>
    <line x1="32" y1="32" x2="44" y2="12"/>
    <line x1="16" y1="26" x2="28" y2="20"/>
  </g>`,
  // L – thumb up, index points out (L-shape)
  'L': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="30" width="30" height="18" rx="5"/>
    <line x1="16" y1="38" x2="4"  y2="38"/>
    <line x1="22" y1="30" x2="22" y2="8"/>
  </g>`,
  // M – thumb under first three fingers
  'M': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="12" y="24" width="36" height="22" rx="6"/>
    <line x1="20" y1="24" x2="20" y2="16"/>
    <line x1="30" y1="24" x2="30" y2="14"/>
    <line x1="40" y1="24" x2="40" y2="16"/>
    <line x1="12" y1="32" x2="6"  y2="30"/>
  </g>`,
  // N – thumb under first two fingers
  'N': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="26" width="32" height="20" rx="6"/>
    <line x1="22" y1="26" x2="22" y2="16"/>
    <line x1="32" y1="26" x2="32" y2="14"/>
    <line x1="42" y1="26" x2="42" y2="18"/>
    <line x1="14" y1="34" x2="8"  y2="32"/>
  </g>`,
  // O – fingers and thumb form circle/O
  'O': `<g fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round">
    <ellipse cx="30" cy="30" rx="14" ry="18"/>
  </g>`,
  // P – index points down, middle forward, thumb out
  'P': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="18" y="14" width="24" height="16" rx="5"/>
    <line x1="26" y1="30" x2="26" y2="50"/>
    <line x1="34" y1="30" x2="34" y2="46"/>
    <line x1="18" y1="22" x2="8"  y2="18"/>
  </g>`,
  // Q – index points down, thumb parallel
  'Q': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="18" y="14" width="24" height="14" rx="5"/>
    <line x1="26" y1="28" x2="26" y2="50"/>
    <line x1="18" y1="22" x2="6"  y2="22"/>
    <line x1="18" y1="26" x2="6"  y2="30"/>
  </g>`,
  // R – index & middle crossed
  'R': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="32" width="28" height="16" rx="5"/>
    <line x1="26" y1="32" x2="24" y2="10"/>
    <line x1="32" y1="32" x2="34" y2="10"/>
    <line x1="24" y1="22" x2="34" y2="18"/>
  </g>`,
  // S – fist with thumb across fingers
  'S': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="22" width="32" height="24" rx="7"/>
    <line x1="14" y1="30" x2="46" y2="30"/>
    <line x1="14" y1="30" x2="8"  y2="28"/>
    <line x1="8"  y1="28" x2="8"  y2="36"/>
    <line x1="8"  y1="36" x2="14" y2="36"/>
  </g>`,
  // T – thumb between index and middle
  'T': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="26" width="32" height="20" rx="6"/>
    <line x1="26" y1="26" x2="26" y2="14"/>
    <line x1="14" y1="26" x2="8"  y2="24"/>
    <line x1="8"  y1="24" x2="8"  y2="32"/>
    <line x1="8"  y1="32" x2="14" y2="32"/>
  </g>`,
  // U – index & middle up together
  'U': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="32" width="28" height="16" rx="5"/>
    <line x1="24" y1="32" x2="24" y2="10"/>
    <line x1="32" y1="32" x2="32" y2="10"/>
    <line x1="20" y1="10" x2="28" y2="10"/>
    <line x1="28" y1="10" x2="36" y2="10"/>
  </g>`,
  // V – index & middle spread in V
  'V': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="36" width="28" height="14" rx="5"/>
    <line x1="22" y1="36" x2="16" y2="10"/>
    <line x1="38" y1="36" x2="44" y2="10"/>
  </g>`,
  // W – three fingers spread
  'W': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="12" y="36" width="36" height="12" rx="5"/>
    <line x1="18" y1="36" x2="14" y2="10"/>
    <line x1="30" y1="36" x2="30" y2="10"/>
    <line x1="42" y1="36" x2="46" y2="10"/>
  </g>`,
  // X – index finger hooked
  'X': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="32" width="28" height="16" rx="5"/>
    <path d="M28 32 Q28 20 36 16 Q42 14 42 20 Q40 28 28 32"/>
  </g>`,
  // Y – thumb and pinky extended
  'Y': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="18" y="28" width="24" height="18" rx="5"/>
    <line x1="18" y1="34" x2="4"  y2="28"/>
    <line x1="42" y1="32" x2="52" y2="14"/>
  </g>`,
  // Z – index traces Z in air
  'Z': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="16" y="34" width="28" height="14" rx="5"/>
    <line x1="26" y1="34" x2="26" y2="16"/>
    <path d="M18 16 L38 16 L18 28 L38 28"/>
  </g>`,
  // SPACE – flat open hand
  'Space': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="10" y="30" width="40" height="18" rx="6"/>
    <line x1="14" y1="30" x2="14" y2="18"/>
    <line x1="22" y1="30" x2="22" y2="14"/>
    <line x1="30" y1="30" x2="30" y2="12"/>
    <line x1="38" y1="30" x2="38" y2="14"/>
    <line x1="46" y1="30" x2="46" y2="18"/>
  </g>`,
  // Delete – fist swept outward
  'Delete': `<g fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
    <rect x="14" y="24" width="28" height="22" rx="6"/>
    <line x1="14" y1="32" x2="6"  y2="28"/>
    <line x1="6"  y1="28" x2="6"  y2="36"/>
    <line x1="6"  y1="36" x2="14" y2="36"/>
    <line x1="42" y1="32" x2="52" y2="28"/>
    <path d="M52 28 L56 32 L52 36"/>
  </g>`,
};

// Build the reference grid
const aslGrid  = document.getElementById('asl-ref-grid');
const cellMap  = {}; // key → cell element, for quick highlight

[...'ABCDEFGHIJKLMNOPQRSTUVWXYZ', 'Space', 'Delete'].forEach(key => {
    const cell = document.createElement('div');
    const isSpecial = (key === 'Space' || key === 'Delete');
    cell.className = 'asl-letter-cell' + (isSpecial ? ' asl-special' : '');
    cell.id = `asl-cell-${key}`;

    cell.innerHTML = `
        <svg class="asl-hand-svg" viewBox="0 0 60 60" xmlns="http://www.w3.org/2000/svg">
            ${ASL_SIGNS[key] || ''}
        </svg>
        <span class="asl-letter-name">${key}</span>
    `;

    // Colour the SVG stroke to match theme
    const svgEl = cell.querySelector('svg');
    svgEl.style.color = isSpecial ? 'rgba(176,38,255,0.85)' : 'rgba(160,160,176,0.85)';

    aslGrid.appendChild(cell);
    cellMap[key.toUpperCase()] = cell;

    // Map special keys
    if (key === 'Space')  cellMap['SPACE']  = cell;
    if (key === 'Delete') cellMap['DELETE'] = cell;
    if (key === 'Delete') cellMap['DEL']    = cell;
});

// ── Toggle & Close ─────────────────────────────────────────────
const aslPanel  = document.getElementById('asl-ref-panel');
const aslToggle = document.getElementById('asl-ref-toggle');
const aslClose  = document.getElementById('asl-ref-close');

aslToggle.addEventListener('click', () => {
    aslPanel.classList.toggle('open');
    aslToggle.innerHTML = aslPanel.classList.contains('open')
        ? '<i class="fa-solid fa-xmark"></i><span>Close Guide</span>'
        : '<i class="fa-solid fa-hand-peace"></i><span>ASL Guide</span>';
});

aslClose.addEventListener('click', () => {
    aslPanel.classList.remove('open');
    aslToggle.innerHTML = '<i class="fa-solid fa-hand-peace"></i><span>ASL Guide</span>';
});

// ── Highlight helper ───────────────────────────────────────────
let lastHighlighted = null;

function highlightLetter(letter) {
    if (lastHighlighted) {
        const prev = cellMap[lastHighlighted];
        if (prev) {
            prev.classList.remove('asl-active');
            prev.querySelector('svg').style.color = prev.classList.contains('asl-special')
                ? 'rgba(176,38,255,0.85)' : 'rgba(160,160,176,0.85)';
        }
    }

    const key = letter ? letter.toUpperCase() : null;
    lastHighlighted = key;

    if (key && cellMap[key]) {
        const cell = cellMap[key];
        cell.classList.add('asl-active');
        cell.querySelector('svg').style.color = 'rgba(0,240,255,1)';

        // Auto-scroll the cell into view if the panel is open
        if (aslPanel.classList.contains('open')) {
            cell.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
        }
    }
}

// ── WebSocket ──────────────────────────────────────────────────
function connect() {
    ws = new WebSocket(WS_URL);

    ws.onopen = () => {
        connDot.classList.add('connected');
        connStatus.textContent = 'Connected & Active';
        console.log("WebSocket connected");
    };

    ws.onmessage = (event) => {
        const data = JSON.parse(event.data);

        // Update Video Feed
        if (data.image) {
            videoFeed.src = data.image;
        }

        // Handle Prediction
        const char = data.prediction;
        const conf = data.confidence;

        if (char && conf > 0.6) {
            liveChar.textContent = char;
            predProgress.style.width = `${data.progress * 100}%`;

            bigLetter.textContent = char;
            bigLetter.classList.add('active');

            confVal.textContent = `${(conf * 100).toFixed(0)}%`;
            confBar.style.width = `${conf * 100}%`;

            confBar.style.background = conf > 0.8
                ? 'linear-gradient(90deg, #00f0ff, #00e676)'
                : 'linear-gradient(90deg, #b026ff, #00f0ff)';

            // Highlight in reference chart
            highlightLetter(char);

        } else {
            liveChar.textContent = '-';
            predProgress.style.width = '0%';
            bigLetter.classList.remove('active');
            confBar.style.width = '0%';
            highlightLetter(null);
        }

        // Update words and sentences
        wordBox.textContent    = data.word     || '...';
        sentenceBox.textContent = data.sentence || '...';

        // FPS counter
        const now = performance.now();
        if (now - lastFrameTime > 1000) {
            fpsCounter.textContent = `${fpsCount} FPS`;
            fpsCount = 0;
            lastFrameTime = now;
        }
        fpsCount++;
    };

    ws.onclose = () => {
        connDot.classList.remove('connected');
        connStatus.textContent = 'Disconnected. Retrying...';
        setTimeout(connect, 3000);
    };

    ws.onerror = (err) => {
        console.error("WS Error:", err);
    };
}

// Clear button
btnClear.addEventListener('click', () => {
    wordBox.textContent     = '...';
    sentenceBox.textContent = '...';
    bigLetter.textContent   = '?';
    highlightLetter(null);
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send("CLEAR");
    }
});

// Start connection
connect();

