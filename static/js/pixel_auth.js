/**
 * pixel_auth.js
 * Handles the 3×3 pixel authentication grid interactions.
 */

const selectedNodes = {};   // gridId → [index, ...]

/**
 * Toggle a pixel node in the grid.
 * @param {HTMLElement} node  - clicked .pixel-node element
 * @param {string} inputId    - hidden <input> id to store pattern
 */
function togglePixel(node, inputId) {
    const gridEl  = node.closest('.pixel-grid');
    const gridId  = gridEl.id;
    const index   = parseInt(node.dataset.index, 10);

    if (!selectedNodes[gridId]) selectedNodes[gridId] = [];

    const arr = selectedNodes[gridId];
    const pos = arr.indexOf(index);

    if (pos === -1) {
        // Add
        arr.push(index);
        node.classList.add('selected');
        node.dataset.order = arr.length;

        // Ripple effect
        const ripple = document.createElement('span');
        ripple.className = 'pixel-ripple';
        node.appendChild(ripple);
        setTimeout(() => ripple.remove(), 600);

        // Draw path lines between nodes
        drawConnections(gridEl, arr);
    } else {
        // Remove – clear all nodes after it to keep sequence clean
        const removed = arr.splice(pos);
        removed.forEach(idx => {
            const n = gridEl.querySelector(`[data-index="${idx}"]`);
            if (n) {
                n.classList.remove('selected');
                delete n.dataset.order;
            }
        });
        // Re-draw
        arr.forEach((idx, i) => {
            const n = gridEl.querySelector(`[data-index="${idx}"]`);
            if (n) n.dataset.order = i + 1;
        });
        drawConnections(gridEl, arr);
    }

    updatePatternInput(gridId, inputId);
    updatePatternDisplay(gridId);
}

/**
 * Update the hidden input value with comma-separated sequence.
 */
function updatePatternInput(gridId, inputId) {
    const arr  = selectedNodes[gridId] || [];
    const inp  = document.getElementById(inputId);
    if (inp) inp.value = arr.join(',');
}

/**
 * Update the visual display beneath the grid.
 */
function updatePatternDisplay(gridId) {
    const arr      = selectedNodes[gridId] || [];
    const display  = document.getElementById(gridId.replace('PixelGrid', 'PatternDisplay')
                                                    .replace('authPixelGrid', 'authPatternText')
                                                    .replace('regPixelGrid', 'regPatternDisplay'));

    // For register page
    const regDisplay = document.getElementById('regPatternDisplay');
    // For auth page
    const authText   = document.getElementById('authPatternText');
    const authDots   = document.getElementById('authPatternDots');

    if (regDisplay && gridId === 'regPixelGrid') {
        regDisplay.textContent = arr.length ? arr.join(' → ') : '–';
    }
    if (authText && gridId === 'authPixelGrid') {
        authText.textContent = arr.length ? arr.join(' → ') : '–';
    }
    if (authDots && gridId === 'authPixelGrid') {
        authDots.innerHTML = arr.map((n, i) => `
            <span class="pattern-dot" style="animation-delay:${i * 0.1}s">${n}</span>
        `).join('<i class="bi bi-arrow-right mx-1 small text-muted"></i>');
    }
}

/**
 * Clear all selections in a grid.
 */
function clearPixel(inputId, gridId, dotsId, textId) {
    selectedNodes[gridId] = [];
    const gridEl = document.getElementById(gridId);
    if (!gridEl) return;

    gridEl.querySelectorAll('.pixel-node').forEach(n => {
        n.classList.remove('selected');
        delete n.dataset.order;
    });

    // Remove canvas lines
    const canvas = gridEl.parentElement.querySelector('.pixel-canvas');
    if (canvas) canvas.getContext('2d').clearRect(0, 0, canvas.width, canvas.height);

    const inp = document.getElementById(inputId);
    if (inp) inp.value = '';

    if (dotsId) {
        const dots = document.getElementById(dotsId);
        if (dots) dots.innerHTML = '';
    }
    if (textId) {
        const txt = document.getElementById(textId);
        if (txt) txt.textContent = '–';
    }

    const regDisplay = document.getElementById('regPatternDisplay');
    if (regDisplay) regDisplay.textContent = '–';
}

/**
 * Draw connector lines between selected nodes on an overlay canvas.
 */
function drawConnections(gridEl, arr) {
    // Get or create canvas overlay
    let canvas = gridEl.parentElement.querySelector('.pixel-canvas');
    if (!canvas) {
        canvas = document.createElement('canvas');
        canvas.className = 'pixel-canvas';
        gridEl.parentElement.appendChild(canvas);
    }

    const rect = gridEl.getBoundingClientRect();
    const pRect = gridEl.parentElement.getBoundingClientRect();

    canvas.width  = pRect.width;
    canvas.height = pRect.height;
    canvas.style.position = 'absolute';
    canvas.style.top      = (rect.top - pRect.top) + 'px';
    canvas.style.left     = (rect.left - pRect.left) + 'px';
    canvas.style.width    = rect.width + 'px';
    canvas.style.height   = rect.height + 'px';
    canvas.style.pointerEvents = 'none';
    canvas.style.zIndex   = '1';

    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (arr.length < 2) return;

    const nodeSize = rect.width / 3;

    function getCenter(index) {
        const row = Math.floor((index - 1) / 3);
        const col = (index - 1) % 3;
        return {
            x: col * nodeSize + nodeSize / 2,
            y: row * nodeSize + nodeSize / 2
        };
    }

    ctx.strokeStyle = 'rgba(139, 92, 246, 0.8)';
    ctx.lineWidth   = 2.5;
    ctx.lineCap     = 'round';
    ctx.setLineDash([6, 3]);

    ctx.beginPath();
    const start = getCenter(arr[0]);
    ctx.moveTo(start.x, start.y);
    for (let i = 1; i < arr.length; i++) {
        const p = getCenter(arr[i]);
        ctx.lineTo(p.x, p.y);
    }
    ctx.stroke();
}

// Init on DOM ready
document.addEventListener('DOMContentLoaded', () => {
    // Make grid container relative for canvas overlay
    document.querySelectorAll('.pixel-grid-container').forEach(c => {
        if (getComputedStyle(c).position === 'static') {
            c.style.position = 'relative';
        }
    });
});
