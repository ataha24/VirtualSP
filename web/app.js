/**
 * VirtualSP - Clinical Training Platform
 * Standardized patient simulation
 */

const SpeechRecognitionImpl = window.SpeechRecognition || window.webkitSpeechRecognition;

const THEME_ICONS = {
    sun: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
    moon: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
};

// Bring-your-own-key providers. Only ones tested end to end are offered; the
// server enforces the same list (ALLOWED_LLM_BASE_URLS in src/api/main.py).
// Both speak the OpenAI wire format, so they reach the server as provider
// "openai" with their own base URL. Key instructions: docs/api-keys.md.
const PROVIDER_PRESETS = {
    gemini: {
        label: 'Google Gemini',
        provider: 'openai',
        baseUrl: 'https://generativelanguage.googleapis.com/v1beta/openai/',
        model: 'gemini-3.5-flash-lite',
        keyUrl: 'https://aistudio.google.com/apikey',
        note: 'Free tier with plenty of room for a full encounter; no credit card needed.',
    },
    groq: {
        label: 'Groq',
        provider: 'openai',
        baseUrl: 'https://api.groq.com/openai/v1',
        model: 'openai/gpt-oss-120b',
        keyUrl: 'https://console.groq.com/keys',
        note: 'Very fast, but the free tier allows only a couple of questions a minute; the app pauses and resends for you.',
    },
};

class NeuroSim {
    constructor() {
        this.sessionId = null;
        this.session = null;   // signed encounter state; refreshed every turn
        this.timerInterval = null;
        this.startTime = null;
        this.turnCount = 0;
        this.symptomsFound = 0;
        this.currentTrust = 0.5;
        this.currentFrustration = 0.0;
        this.trustHistory = [0.5];
        this.frustrationHistory = [0.0];
        this.stateChangesLog = [];
        this.debugMode = false;
        this.currentCase = null;
        this.ragPreviewCase = null;
        this.ragCorpusFiles = [];
        this.ragUploadedCorpusId = null;
        this.ragCorpusFingerprint = null;

        // Audio recording
        this.recognition = null;
        this.isRecording = false;

        // Hints tracking
        this.currentHints = [];  // Hints for current case
        this.hintsUsed = 0;       // How many hints used this encounter

        // Settings with slider values
        this.settings = {
            difficulty: 3,              // 1-5 scale
            stateVisibility: 'hidden',  // 'hidden', 'visible', 'debrief'
            trustVariance: 0,           // 0-100%
            volatilityVariance: 0,      // 0-100%
            literacyVariance: 0,        // 0-100%
            showGrade: true,
            showMissed: true,
            showTimeline: true,
            enableMic: true,
            autoSend: false,
            llmProvider: 'gemini',     // key into PROVIDER_PRESETS
            llmModel: '',              // optional override of the preset's default model
        };

        // Neurology-focused case metadata
        this.caseMetadata = {
            'mca_stroke_left': {
                category: 'Stroke - Anterior Circulation',
                anatomicalRegion: 'Left MCA Territory',
                teaser: '"My right arm feels weak and I can\'t find the right words..."',
                keyFindings: ['Aphasia', 'Right hemiparesis', 'Facial droop'],
                urgency: 'high'
            },
            'brainstem_stroke': {
                category: 'Stroke - Posterior Circulation',
                anatomicalRegion: 'Lateral Medulla (Wallenberg)',
                teaser: '"The room won\'t stop spinning and I keep choking on water..."',
                keyFindings: ['Vertigo', 'Dysphagia', 'Crossed sensory'],
                urgency: 'high'
            },
            'stroke_mimic': {
                category: 'Stroke Mimic',
                anatomicalRegion: 'Migraine with aura',
                teaser: '"I\'ve had these headaches before, but this time my arm went numb..."',
                keyFindings: ['Visual aura', 'Sensory symptoms', 'Headache'],
                urgency: 'medium'
            }
        };

        // Difficulty descriptions
        this.difficultyLabels = ['Very Easy', 'Easy', 'Moderate', 'Hard', 'Expert'];

        this.init();
    }

    init() {
        this.loadSettings();
        this.initTheme();
        this.bindEvents();
        this.loadCases();
        // Links from other pages (e.g. How it works) can open Settings directly
        if (location.hash === '#settings') this.showScreen('settingsScreen');
    }

    // ================================
    // LLM CREDENTIALS (bring your own key)
    // ================================

    getProviderPreset() {
        return PROVIDER_PRESETS[this.settings.llmProvider] || PROVIDER_PRESETS.gemini;
    }

    /**
     * The key lives in sessionStorage, not localStorage, so it is dropped when
     * the tab closes. Medical students often work on shared library machines.
     */
    getApiKey() {
        return sessionStorage.getItem('virtualsp-api-key') || '';
    }

    setApiKey(key) {
        if (key) {
            sessionStorage.setItem('virtualsp-api-key', key);
        } else {
            sessionStorage.removeItem('virtualsp-api-key');
        }
    }

    hasUsableCredentials() {
        return Boolean(this.getApiKey());
    }

    llmHeaders() {
        const preset = this.getProviderPreset();
        const headers = { 'Content-Type': 'application/json' };

        headers['X-LLM-Provider'] = preset.provider;
        const model = (this.settings.llmModel || '').trim() || preset.model;
        if (model) headers['X-LLM-Model'] = model;
        if (preset.baseUrl) headers['X-LLM-Base-Url'] = preset.baseUrl;

        const key = this.getApiKey();
        if (key) headers['X-LLM-Api-Key'] = key;

        return headers;
    }

    /** Refresh the "where do I get a key" line under the provider dropdown. */
    updateProviderHint() {
        const hint = document.getElementById('providerHint');
        if (!hint) return;

        const preset = this.getProviderPreset();
        hint.innerHTML = `${preset.note} ` +
            `<a href="${preset.keyUrl}" target="_blank" rel="noopener">Get a ${preset.label} key</a> · ` +
            `<a href="/static/api-keys.html" target="_blank" rel="noopener">Full guide</a>`;
    }

    /** POST JSON with the caller's LLM credentials attached. */
    async apiPost(path, body) {
        const response = await fetch(path, {
            method: 'POST',
            headers: this.llmHeaders(),
            body: JSON.stringify(body || {}),
        });
        if (response.status === 401) {
            throw new Error('This encounter could not be verified. Please start a new one.');
        }
        return response;
    }

    // ================================
    // SETTINGS MANAGEMENT
    // ================================
    loadSettings() {
        const saved = localStorage.getItem('virtualsp-settings');
        if (saved) {
            try {
                this.settings = { ...this.settings, ...JSON.parse(saved) };
                // A provider saved before the list was trimmed falls back to Gemini
                if (!PROVIDER_PRESETS[this.settings.llmProvider]) this.settings.llmProvider = 'gemini';
            } catch (e) {
                console.error('Failed to load settings:', e);
            }
        }
        this.applySettingsToUI();
    }

    saveSettings() {
        this.collectSettingsFromUI();
        localStorage.setItem('virtualsp-settings', JSON.stringify(this.settings));
        this.showToast('success', 'Settings Saved', 'Your preferences have been updated');
    }

    resetSettings() {
        this.settings = {
            difficulty: 3,
            stateVisibility: 'hidden',
            trustVariance: 0,
            volatilityVariance: 0,
            literacyVariance: 0,
            showGrade: true,
            showMissed: true,
            showTimeline: true,
            enableMic: true,
            autoSend: false,
            llmProvider: 'gemini',
            llmModel: '',
        };
        this.applySettingsToUI();
        this.saveSettings();
    }

    applySettingsToUI() {
        // Difficulty slider
        const diffSlider = document.getElementById('difficultySlider');
        const diffDisplay = document.getElementById('difficultyDisplay');
        if (diffSlider) {
            diffSlider.value = this.settings.difficulty;
            if (diffDisplay) diffDisplay.textContent = this.difficultyLabels[this.settings.difficulty - 1];
        }

        // Visibility toggle buttons
        document.querySelectorAll('.vis-option').forEach(btn => {
            btn.classList.toggle('active', btn.dataset.value === this.settings.stateVisibility);
        });

        // Variance sliders
        this.setSliderValue('trustVariance', this.settings.trustVariance);
        this.setSliderValue('volatilityVariance', this.settings.volatilityVariance);
        this.setSliderValue('literacyVariance', this.settings.literacyVariance);

        // Toggle switches
        this.setToggle('showGrade', this.settings.showGrade);
        this.setToggle('showMissed', this.settings.showMissed);
        this.setToggle('showTimeline', this.settings.showTimeline);
        this.setToggle('enableMic', this.settings.enableMic);
        this.setToggle('autoSend', this.settings.autoSend);

        // LLM provider select
        const providerSelect = document.getElementById('llmProviderSelect');
        if (providerSelect) providerSelect.value = this.settings.llmProvider || 'gemini';

        const modelInput = document.getElementById('llmModelInput');
        if (modelInput) modelInput.placeholder = this.getProviderPreset().model || 'default';
        if (modelInput) modelInput.value = this.settings.llmModel || '';

        const keyInput = document.getElementById('llmApiKeyInput');
        if (keyInput) keyInput.value = this.getApiKey();

        this.updateProviderHint();
    }

    setSliderValue(id, value) {
        const slider = document.getElementById(id);
        const display = document.getElementById(id + 'Display');
        if (slider) slider.value = value;
        if (display) display.textContent = value + '%';
    }

    setToggle(id, checked) {
        const el = document.getElementById(id);
        if (el) el.checked = checked;
    }

    collectSettingsFromUI() {
        // Difficulty
        const diffSlider = document.getElementById('difficultySlider');
        if (diffSlider) this.settings.difficulty = parseInt(diffSlider.value);

        // Visibility - already set by click handler

        // Variance sliders
        this.settings.trustVariance = parseInt(document.getElementById('trustVariance')?.value || 0);
        this.settings.volatilityVariance = parseInt(document.getElementById('volatilityVariance')?.value || 0);
        this.settings.literacyVariance = parseInt(document.getElementById('literacyVariance')?.value || 0);

        // Toggles
        this.settings.showGrade = document.getElementById('showGrade')?.checked ?? true;
        this.settings.showMissed = document.getElementById('showMissed')?.checked ?? true;
        this.settings.showTimeline = document.getElementById('showTimeline')?.checked ?? true;
        this.settings.enableMic = document.getElementById('enableMic')?.checked ?? true;
        this.settings.autoSend = document.getElementById('autoSend')?.checked ?? false;

        // LLM provider
        const providerSelect = document.getElementById('llmProviderSelect');
        if (providerSelect) this.settings.llmProvider = providerSelect.value;

        const modelInput = document.getElementById('llmModelInput');
        if (modelInput) this.settings.llmModel = modelInput.value.trim();

        // The API key is deliberately kept out of this.settings so it never
        // reaches localStorage alongside the other preferences.
        const keyInput = document.getElementById('llmApiKeyInput');
        if (keyInput) this.setApiKey(keyInput.value.trim());
    }

    // ================================
    // THEME MANAGEMENT
    // ================================
    initTheme() {
        const saved = localStorage.getItem('virtualsp-theme');
        const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
        const theme = saved || (prefersDark ? 'dark' : 'light');
        this.setTheme(theme);
    }

    setTheme(theme) {
        document.documentElement.setAttribute('data-theme', theme);
        localStorage.setItem('virtualsp-theme', theme);
        const icon = document.getElementById('themeIcon');
        if (icon) icon.innerHTML = theme === 'dark' ? THEME_ICONS.sun : THEME_ICONS.moon;
    }

    toggleTheme() {
        const current = document.documentElement.getAttribute('data-theme');
        this.setTheme(current === 'dark' ? 'light' : 'dark');
    }

    // ================================
    // EVENT BINDINGS
    // ================================
    bindEvents() {
        // Theme toggle
        document.getElementById('themeToggle')?.addEventListener('click', () => this.toggleTheme());

        // Logo home link
        document.querySelector('.logo')?.addEventListener('click', () => this.resetToHome());

        document.querySelectorAll('[data-goto]').forEach(el =>
            el.addEventListener('click', () => this.showScreen(el.dataset.goto)));

        // Navigation tabs
        document.querySelectorAll('.nav-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                this.showScreen(tab.dataset.screen);
            });
        });

        // Difficulty slider
        const diffSlider = document.getElementById('difficultySlider');
        const diffDisplay = document.getElementById('difficultyDisplay');
        diffSlider?.addEventListener('input', () => {
            if (diffDisplay) diffDisplay.textContent = this.difficultyLabels[diffSlider.value - 1];
        });

        // Visibility toggle buttons
        document.querySelectorAll('.vis-option').forEach(btn => {
            btn.addEventListener('click', () => {
                document.querySelectorAll('.vis-option').forEach(b => b.classList.remove('active'));
                btn.classList.add('active');
                this.settings.stateVisibility = btn.dataset.value;
            });
        });

        // Variance sliders - update display on change
        ['trustVariance', 'volatilityVariance', 'literacyVariance'].forEach(id => {
            const slider = document.getElementById(id);
            const display = document.getElementById(id + 'Display');
            slider?.addEventListener('input', () => {
                if (display) display.textContent = slider.value + '%';
            });
        });

        // Save/Reset settings
        document.getElementById('saveSettings')?.addEventListener('click', () => this.saveSettings());
        document.getElementById('resetSettings')?.addEventListener('click', () => this.resetSettings());

        // Provider / API key controls
        document.getElementById('llmProviderSelect')?.addEventListener('change', (e) => {
            this.settings.llmProvider = e.target.value;
            const modelInput = document.getElementById('llmModelInput');
            if (modelInput) {
                modelInput.value = '';
                modelInput.placeholder = this.getProviderPreset().model || 'default';
            }
            this.settings.llmModel = '';
            this.updateProviderHint();
        });

        document.getElementById('toggleKeyVisibility')?.addEventListener('click', () => {
            const input = document.getElementById('llmApiKeyInput');
            if (input) input.type = input.type === 'password' ? 'text' : 'password';
        });

        document.getElementById('clearApiKey')?.addEventListener('click', () => {
            const input = document.getElementById('llmApiKeyInput');
            if (input) input.value = '';
            this.setApiKey('');
            this.showToast('info', 'API Key Cleared', 'Your key has been removed from this browser.');
        });

        // Persist the key as soon as it is entered, so a trainee who forgets to
        // hit Save still gets a working encounter.
        document.getElementById('llmApiKeyInput')?.addEventListener('change', (e) => {
            this.setApiKey(e.target.value.trim());
        });

        // Send button
        document.getElementById('sendButton')?.addEventListener('click', () => this.sendMessage());

        // Enter key to send
        document.getElementById('messageInput')?.addEventListener('keydown', (e) => {
            if (e.key === 'Enter' && !e.shiftKey) {
                e.preventDefault();
                this.sendMessage();
            }
        });

        // Debug toggle
        document.getElementById('debugToggle')?.addEventListener('click', () => this.toggleDebug());

        // End encounter button
        document.getElementById('endEncounterBtn')?.addEventListener('click', () => this.endEncounter());

        // Debrief buttons
        document.getElementById('newEncounterBtn')?.addEventListener('click', () => this.resetToHome());
        document.getElementById('viewTranscriptBtn')?.addEventListener('click', () => this.showTranscript());

        // Microphone: click to start dictating, click again to stop
        const micButton = document.getElementById('micButton');
        if (micButton) {
            if (!SpeechRecognitionImpl) {
                micButton.hidden = true;
            } else {
                micButton.addEventListener('click', () =>
                    this.isRecording ? this.stopRecording() : this.startRecording());
            }
        }

        // Hint button
        document.getElementById('hintButton')?.addEventListener('click', () => this.showHint());

        // Labs/Imaging button
        document.getElementById('labsImagingBtn')?.addEventListener('click', () => this.openLabsImaging());
        document.getElementById('labsModalClose')?.addEventListener('click', () => this.closeLabsImaging());
        document.getElementById('labsModalOverlay')?.addEventListener('click', (e) => {
            if (e.target.id === 'labsModalOverlay') this.closeLabsImaging();
        });

        // Labs/Imaging tabs
        document.querySelectorAll('.labs-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.labs-tab').forEach(t => t.classList.remove('active'));
                tab.classList.add('active');
                document.querySelectorAll('.labs-tab-content').forEach(c => c.classList.remove('active'));
                const targetId = tab.dataset.tab === 'labs' ? 'labsTabContent' : 'imagingTabContent';
                document.getElementById(targetId)?.classList.add('active');
            });
        });

        // Briefing screen buttons
        document.getElementById('beginEncounterBtn')?.addEventListener('click', () => this.startEncounterFromBriefing());
        document.getElementById('briefingBack')?.addEventListener('click', () => this.showScreen('caseSelectionScreen'));

        // RAG case lab buttons
        document.getElementById('ragPreviewBtn')?.addEventListener('click', () => this.previewRAGCase());
        document.getElementById('ragStartBtn')?.addEventListener('click', () => this.startRAGSessionFromPreview());

        // RAG drag-and-drop corpus upload
        document.getElementById('ragBrowseFilesBtn')?.addEventListener('click', () => {
            document.getElementById('ragCorpusFileInput')?.click();
        });
        document.getElementById('ragCorpusFileInput')?.addEventListener('change', (event) => {
            this.addRAGCorpusFiles(event.target?.files || []);
            event.target.value = '';
        });
        document.getElementById('ragClearFilesBtn')?.addEventListener('click', () => this.clearRAGCorpusFiles());
        document.getElementById('ragSelectedCorpusFiles')?.addEventListener('click', (event) => {
            const btn = event.target.closest('[data-remove-index]');
            if (!btn) return;
            const idx = Number(btn.dataset.removeIndex);
            if (Number.isNaN(idx)) return;
            this.removeRAGCorpusFile(idx);
        });

        // RAG drag-and-drop
        const dropZone = document.getElementById('ragDropZone');
        if (dropZone) {
            dropZone.addEventListener('dragover', (event) => {
                event.preventDefault();
                dropZone.classList.add('drag-over');
            });
            dropZone.addEventListener('dragleave', () => {
                dropZone.classList.remove('drag-over');
            });
            dropZone.addEventListener('drop', (event) => {
                event.preventDefault();
                dropZone.classList.remove('drag-over');
                const files = event.dataTransfer?.files || [];
                this.addRAGCorpusFiles(files);
            });
        }
    }

    // ================================
    // LABS & IMAGING
    // ================================
    async openLabsImaging() {
        const overlay = document.getElementById('labsModalOverlay');
        if (!overlay || !this.sessionId) return;

        overlay.classList.remove('hidden');

        try {
            const response = await this.apiPost('/api/session/studies', { session: this.session });
            if (!response.ok) throw new Error('Failed to fetch studies');
            const data = await response.json();

            // Render labs
            const labsList = document.getElementById('labsList');
            if (data.labs && data.labs.length > 0) {
                labsList.innerHTML = data.labs.map(lab => `
                    <div class="study-card" onclick="this.classList.toggle('expanded')">
                        <div class="study-card-header">
                            <span class="study-name">${lab.name}</span>
                            <span class="study-expand">▼</span>
                        </div>
                        <div class="study-result">
                            <pre>${lab.result}</pre>
                        </div>
                    </div>
                `).join('');
            } else {
                labsList.innerHTML = '<p class="studies-empty">No labs available for this case.</p>';
            }

            // Render imaging
            const imagingList = document.getElementById('imagingList');
            if (data.imaging && data.imaging.length > 0) {
                imagingList.innerHTML = data.imaging.map(img => {
                    if (img.type === 'image') {
                        return `
                            <div class="study-card expanded">
                                <div class="study-card-header">
                                    <span class="study-name">${img.name}</span>
                                </div>
                                <div class="study-result">
                                    <img src="${img.result_path}" alt="${img.name}" class="study-image" onclick="window.open('${img.result_path}', '_blank')">
                                    ${img.description ? '<p class="study-description">' + img.description + '</p>' : ''}
                                </div>
                            </div>
                        `;
                    } else {
                        return `
                            <div class="study-card" onclick="this.classList.toggle('expanded')">
                                <div class="study-card-header">
                                    <span class="study-name">${img.name}</span>
                                    <span class="study-expand">▼</span>
                                </div>
                                <div class="study-result">
                                    <pre>${img.result}</pre>
                                </div>
                            </div>
                        `;
                    }
                }).join('');
            } else {
                imagingList.innerHTML = '<p class="studies-empty">No imaging available for this case.</p>';
            }
        } catch (err) {
            console.error('Failed to load studies:', err);
            this.showToast('error', 'Error', 'Failed to load labs/imaging data');
        }
    }

    closeLabsImaging() {
        document.getElementById('labsModalOverlay')?.classList.add('hidden');
    }

    // ================================
    // LABS & IMAGING
    // ================================
    async openLabsImaging() {
        const overlay = document.getElementById('labsModalOverlay');
        if (!overlay || !this.sessionId) return;

        overlay.classList.remove('hidden');

        try {
            const response = await this.apiPost('/api/session/studies', { session: this.session });
            if (!response.ok) throw new Error('Failed to fetch studies');
            const data = await response.json();

            // Render labs
            const labsList = document.getElementById('labsList');
            if (data.labs && data.labs.length > 0) {
                labsList.innerHTML = data.labs.map(lab => `
                    <div class="study-card" onclick="this.classList.toggle('expanded')">
                        <div class="study-card-header">
                            <span class="study-name">${lab.name}</span>
                            <span class="study-expand">▼</span>
                        </div>
                        <div class="study-result">
                            <pre>${lab.result}</pre>
                        </div>
                    </div>
                `).join('');
            } else {
                labsList.innerHTML = '<p class="studies-empty">No labs available for this case.</p>';
            }

            // Render imaging
            const imagingList = document.getElementById('imagingList');
            if (data.imaging && data.imaging.length > 0) {
                imagingList.innerHTML = data.imaging.map(img => {
                    if (img.type === 'image') {
                        return `
                            <div class="study-card expanded">
                                <div class="study-card-header">
                                    <span class="study-name">${img.name}</span>
                                </div>
                                <div class="study-result">
                                    <img src="${img.result_path}" alt="${img.name}" class="study-image" onclick="window.open('${img.result_path}', '_blank')">
                                </div>
                            </div>
                        `;
                    } else {
                        return `
                            <div class="study-card" onclick="this.classList.toggle('expanded')">
                                <div class="study-card-header">
                                    <span class="study-name">${img.name}</span>
                                    <span class="study-expand">▼</span>
                                </div>
                                <div class="study-result">
                                    <pre>${img.result}</pre>
                                </div>
                            </div>
                        `;
                    }
                }).join('');
            } else {
                imagingList.innerHTML = '<p class="studies-empty">No imaging available for this case.</p>';
            }
        } catch (err) {
            console.error('Failed to load studies:', err);
            this.showToast('error', 'Error', 'Failed to load labs/imaging data');
        }
    }

    closeLabsImaging() {
        document.getElementById('labsModalOverlay')?.classList.add('hidden');
    }

    // ================================
    // TOAST NOTIFICATIONS
    // ================================
    showToast(type, title, message, duration = 4000) {
        const container = document.getElementById('toastContainer');
        if (!container) return;

        const toast = document.createElement('div');
        toast.className = `toast ${type}`;
        toast.innerHTML = `
            <div class="toast-content">
                <div class="toast-title">${title}</div>
                ${message ? `<div class="toast-message">${message}</div>` : ''}
            </div>
        `;

        container.appendChild(toast);

        setTimeout(() => {
            toast.style.animation = 'toastSlide 0.3s ease-out reverse';
            setTimeout(() => toast.remove(), 300);
        }, duration);
    }

    // ================================
    // CASE LOADING & RENDERING
    // ================================
    async loadCases() {
        try {
            const response = await fetch('/api/cases');
            const data = await response.json();
            this.renderCases(data.cases);
        } catch (error) {
            console.error('Failed to load cases:', error);
            this.renderCases([
                { case_id: 'mca_stroke_left', diagnosis: 'Left MCA Stroke', difficulty: 5 },
                { case_id: 'brainstem_stroke', diagnosis: 'Brainstem Stroke (Wallenberg)', difficulty: 7 },
                { case_id: 'stroke_mimic', diagnosis: 'Stroke Mimic', difficulty: 6 },
            ]);
        }
    }

    renderCases(cases) {
        const container = document.getElementById('caseList');
        if (!container) return;

        // Store full case data for hints later
        this.casesData = {};
        cases.forEach(c => this.casesData[c.case_id] = c);

        // Update case count in hero stats
        const caseCountEl = document.getElementById('caseCount');
        if (caseCountEl) {
            caseCountEl.textContent = cases.length;
        } else {
            console.warn('caseCount element not found');
        }

        container.innerHTML = cases.map((c, i) => {
            // Use display info from case JSON (vague descriptions)
            const displayCategory = c.display_category || 'Clinical Case';
            const displayPresentation = c.display_presentation || 'Standardized patient encounter';
            const b = c.briefing || {};
            const sex = (b.gender || '').charAt(0).toUpperCase();
            const patient = [b.age ? `${b.age}${sex}` : '', b.setting || ''].filter(Boolean).join(' · ');
            const difficultyBars = this.getDifficultyBars(c.difficulty);

            return `
                <button type="button" class="case-card" data-case-id="${c.case_id}">
                    <span class="case-room">${String(i + 1).padStart(2, '0')}</span>
                    <span class="case-info">
                        <span class="case-title">${displayCategory}</span>
                        <span class="case-category">${displayPresentation}</span>
                    </span>
                    <span class="case-patient">${patient}</span>
                    <span class="case-difficulty">
                        <span class="difficulty-bar">${difficultyBars}</span>
                        <span class="difficulty-label">${c.difficulty}/10</span>
                    </span>
                    <span class="case-start">Open chart</span>
                </button>
            `;
        }).join('');

        container.querySelectorAll('.case-card').forEach(card => {
            card.addEventListener('click', () => this.showBriefing(card.dataset.caseId));
        });
    }

    getDifficultyBars(difficulty) {
        return Array.from({ length: 5 }, (_, i) => {
            const filled = i < Math.ceil(difficulty / 2);
            const level = difficulty >= 8 ? 'critical' : difficulty >= 6 ? 'high' : '';
            return `<span class="difficulty-segment ${filled ? 'filled' : ''} ${filled ? level : ''}"></span>`;
        }).join('');
    }

    // ================================
    // BRIEFING SCREEN
    // ================================
    showBriefing(caseId) {
        const caseData = this.casesData?.[caseId];
        if (!caseData) {
            this.showToast('error', 'Error', 'Case data not found');
            return;
        }

        // Store pending case for when they click "Begin Encounter"
        this.pendingCaseId = caseId;

        const briefing = caseData.briefing || {};
        const vitals = briefing.vitals || {};

        // Populate briefing screen
        document.getElementById('briefingName').textContent = briefing.patient_name || 'Unknown';
        document.getElementById('briefingAge').textContent = briefing.age ? `${briefing.age} years` : '-';
        document.getElementById('briefingSex').textContent = briefing.gender || '-';
        document.getElementById('briefingOccupation').textContent = briefing.occupation || 'Not specified';

        // Vitals
        document.getElementById('vitalBP').textContent = vitals.bp || '-';
        document.getElementById('vitalHR').textContent = vitals.hr || '-';
        document.getElementById('vitalRR').textContent = vitals.rr || '-';
        document.getElementById('vitalTemp').textContent = vitals.temp || '-';
        document.getElementById('vitalO2').textContent = vitals.o2_sat || '-';

        // Chief Complaint preview
        document.getElementById('briefingCC').textContent = `"${briefing.chief_complaint_preview || 'Patient presents with symptoms...'}"`;

        // Setting
        document.getElementById('briefingSetting').textContent = briefing.setting || 'Outpatient Clinic';

        // Instructions
        const instructionsList = document.getElementById('briefingInstructions');
        const instructions = briefing.instructions || ['Take a focused history', 'Establish rapport'];
        instructionsList.innerHTML = instructions.map(i => `<li>${i}</li>`).join('');

        // Show briefing screen
        this.showScreen('briefingScreen');
    }

    async startEncounterFromBriefing() {
        if (!this.pendingCaseId) return;
        await this.startSession(this.pendingCaseId);
    }

    // ================================
    // RAG CASE LAB
    // ================================
    getRAGCorpusFileFingerprint() {
        return this.ragCorpusFiles
            .map(file => `${file.name}:${file.size}:${file.lastModified}`)
            .sort()
            .join('|');
    }

    invalidateRAGCorpusUploadCache() {
        this.ragUploadedCorpusId = null;
        this.ragCorpusFingerprint = null;
    }

    addRAGCorpusFiles(fileList) {
        const acceptedExtensions = ['.pdf', '.txt', '.md', '.rst', '.json', '.csv', '.log'];
        const existing = new Set(
            this.ragCorpusFiles.map(file => `${file.name}:${file.size}:${file.lastModified}`)
        );

        for (const file of Array.from(fileList)) {
            const fileName = file.name || 'unknown';
            const ext = fileName.includes('.') ? `.${fileName.split('.').pop().toLowerCase()}` : '';
            if (!acceptedExtensions.includes(ext)) {
                this.showToast('warning', 'Skipped File', `${fileName} is not a supported corpus file type.`);
                continue;
            }
            const key = `${file.name}:${file.size}:${file.lastModified}`;
            if (existing.has(key)) continue;
            existing.add(key);
            this.ragCorpusFiles.push(file);
        }

        this.invalidateRAGCorpusUploadCache();
        this.renderRAGCorpusFiles();
    }

    removeRAGCorpusFile(index) {
        if (index < 0 || index >= this.ragCorpusFiles.length) return;
        this.ragCorpusFiles.splice(index, 1);
        this.invalidateRAGCorpusUploadCache();
        this.renderRAGCorpusFiles();
    }

    clearRAGCorpusFiles() {
        this.ragCorpusFiles = [];
        this.invalidateRAGCorpusUploadCache();
        this.renderRAGCorpusFiles();
    }

    renderRAGCorpusFiles() {
        const list = document.getElementById('ragSelectedCorpusFiles');
        if (!list) return;

        if (!this.ragCorpusFiles.length) {
            list.innerHTML = '';
            return;
        }

        list.innerHTML = this.ragCorpusFiles.map((file, idx) => `
            <li class="rag-file-item">
                <span>${file.name} (${(file.size / 1024).toFixed(1)} KB)</span>
                <button type="button" class="rag-file-remove" data-remove-index="${idx}" aria-label="Remove file">Remove</button>
            </li>
        `).join('');
    }

    async ensureRAGCorpusUploaded() {
        if (!this.ragCorpusFiles.length) {
            return null;
        }

        const fingerprint = this.getRAGCorpusFileFingerprint();
        if (this.ragUploadedCorpusId && this.ragCorpusFingerprint === fingerprint) {
            return this.ragUploadedCorpusId;
        }

        const formData = new FormData();
        this.ragCorpusFiles.forEach(file => formData.append('files', file, file.name));

        const response = await fetch('/api/cases/rag/upload_corpus', {
            method: 'POST',
            body: formData,
        });
        if (!response.ok) {
            const err = await response.json().catch(() => ({}));
            throw new Error(err.detail || 'Failed to upload corpus files.');
        }

        const payload = await response.json();
        this.ragUploadedCorpusId = payload.corpus_id;
        this.ragCorpusFingerprint = fingerprint;
        return this.ragUploadedCorpusId;
    }

    getRAGCorpusPaths() {
        const corpusInput = document.getElementById('ragCorpusPaths');
        const raw = corpusInput?.value || '';
        return raw
            .split(/\r?\n|,/)
            .map(v => v.trim())
            .filter(Boolean);
    }

    async previewRAGCase() {
        const queryInput = document.getElementById('ragCaseQuery');
        const personaInput = document.getElementById('ragPersonaPreset');
        const difficultyInput = document.getElementById('ragDifficultyInput');
        const previewBtn = document.getElementById('ragPreviewBtn');
        const startBtn = document.getElementById('ragStartBtn');

        const caseQuery = queryInput?.value?.trim();
        if (!caseQuery || caseQuery.length < 8) {
            this.showToast('warning', 'Prompt Too Short', 'Enter a detailed case prompt first.');
            return;
        }

        const difficulty = Math.max(1, Math.min(10, parseInt(difficultyInput?.value || '6', 10)));
        const personaPreset = personaInput?.value || 'guarded';
        const corpusFilePaths = this.getRAGCorpusPaths();

        if (previewBtn) previewBtn.disabled = true;
        if (startBtn) startBtn.disabled = true;

        try {
            const corpusId = await this.ensureRAGCorpusUploaded();
            const payload = {
                case_query: caseQuery,
                difficulty,
                persona_preset: personaPreset,
            };
            if (corpusFilePaths.length > 0) {
                payload.corpus_file_paths = corpusFilePaths;
            }
            if (corpusId) {
                payload.corpus_id = corpusId;
            }

            const response = await fetch('/api/cases/rag/preview', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload),
            });
            if (!response.ok) {
                const err = await response.json().catch(() => ({}));
                throw new Error(err.detail || 'Failed to preview dynamic case');
            }

            const data = await response.json();
            this.ragPreviewCase = data;
            this.renderRAGPreview(data);
            if (startBtn) startBtn.disabled = false;
            this.showToast('success', 'RAG Case Ready', 'Dynamic case preview generated.');
        } catch (error) {
            console.error('Failed to preview RAG case:', error);
            this.showToast('error', 'RAG Preview Failed', error.message || 'Could not generate case preview.');
        } finally {
            if (previewBtn) previewBtn.disabled = false;
        }
    }

    renderRAGPreview(data) {
        const card = document.getElementById('ragPreviewCard');
        if (!card) return;
        card.classList.remove('hidden');

        const symptomsEl = document.getElementById('ragPreviewSymptoms');
        const sourcesEl = document.getElementById('ragPreviewSources');
        const complaintEl = document.getElementById('ragPreviewChiefComplaint');

        const caseIdEl = document.getElementById('ragPreviewCaseId');
        const localizationEl = document.getElementById('ragPreviewLocalization');
        const diagnosisEl = document.getElementById('ragPreviewDiagnosis');

        if (caseIdEl) caseIdEl.textContent = data.case_id || '-';
        if (localizationEl) localizationEl.textContent = data.localization || '-';
        if (diagnosisEl) diagnosisEl.textContent = data.diagnosis || '-';
        if (complaintEl) complaintEl.textContent = data.chief_complaint || '-';

        if (symptomsEl) {
            const symptoms = data.symptoms || [];
            symptomsEl.innerHTML = symptoms.slice(0, 6)
                .map(s => `<li>${s.description || s.name}</li>`)
                .join('');
        }

        if (sourcesEl) {
            const sources = data.retrieved_sources || [];
            sourcesEl.innerHTML = sources.slice(0, 6)
                .map(s => `<li>${s.source_file} (p.${s.page})</li>`)
                .join('');
        }
    }

    async startRAGSessionFromPreview() {
        const queryInput = document.getElementById('ragCaseQuery');
        const personaInput = document.getElementById('ragPersonaPreset');
        const difficultyInput = document.getElementById('ragDifficultyInput');
        const startBtn = document.getElementById('ragStartBtn');

        const caseQuery = queryInput?.value?.trim();
        if (!caseQuery) {
            this.showToast('warning', 'Missing Prompt', 'Enter a RAG case prompt first.');
            return;
        }

        const difficulty = Math.max(1, Math.min(10, parseInt(difficultyInput?.value || '6', 10)));
        const personaPreset = personaInput?.value || 'guarded';
        const corpusFilePaths = this.getRAGCorpusPaths();

        if (startBtn) startBtn.disabled = true;

        try {
            const corpusId = await this.ensureRAGCorpusUploaded();
            const requestBody = {
                case_query: caseQuery,
                difficulty,
                persona_preset: personaPreset,
            };
            if (corpusFilePaths.length > 0) {
                requestBody.corpus_file_paths = corpusFilePaths;
            }
            if (corpusId) {
                requestBody.corpus_id = corpusId;
            }
            const response = await this.apiPost('/api/session/start_rag', requestBody);
            if (!response.ok) {
                const err = await response.json().catch(() => ({}));
                throw new Error(err.detail || 'Failed to start RAG session');
            }

            const data = await response.json();
            this.initializeEncounterFromStart({
                sessionData: data,
                caseKey: this.ragPreviewCase?.case_id || `rag:${caseQuery.slice(0, 24)}`,
                hints: [],
            });
            this.showToast('info', 'RAG Encounter Started', `Speaking with ${data.patient_name}`);
        } catch (error) {
            console.error('Failed to start RAG session:', error);
            this.showToast('error', 'RAG Start Failed', error.message || 'Could not start the dynamic case.');
        } finally {
            if (startBtn) startBtn.disabled = false;
        }
    }

    // ================================
    // SESSION MANAGEMENT
    // ================================
    /**
     * Without a key the server silently falls back to canned heuristic replies,
     * which looks like a broken patient rather than a missing setting.
     */
    requireCredentials() {
        if (this.hasUsableCredentials()) return true;

        const preset = this.getProviderPreset();
        this.showToast(
            'error',
            'API Key Needed',
            `Add your ${preset.label} key in Settings to start an encounter.`
        );
        this.showScreen('settingsScreen');
        document.getElementById('llmApiKeyInput')?.focus();
        return false;
    }

    async startSession(caseId) {
        if (!this.requireCredentials()) return;

        try {
            // Build request with settings
            const requestBody = {
                case_id: caseId,
                difficulty: this.settings.difficulty,
            };

            // Apply variance randomization
            if (this.settings.trustVariance > 0) {
                requestBody.randomize_trust = true;
                requestBody.trust_variance = this.settings.trustVariance / 100;
            }
            if (this.settings.volatilityVariance > 0) {
                requestBody.randomize_volatility = true;
                requestBody.volatility_variance = this.settings.volatilityVariance / 100;
            }
            if (this.settings.literacyVariance > 0) {
                requestBody.randomize_literacy = true;
                requestBody.literacy_variance = this.settings.literacyVariance / 100;
            }

            const response = await this.apiPost('/api/session/start', requestBody);

            if (!response.ok) throw new Error('Failed to start session');

            const data = await response.json();
            const caseData = this.casesData?.[caseId];
            this.initializeEncounterFromStart({
                sessionData: data,
                caseKey: caseId,
                hints: caseData?.hints || [],
            });
            this.showToast('info', 'Encounter Started', `Speaking with ${data.patient_name}`);

        } catch (error) {
            console.error('Failed to start session:', error);
            this.showToast('error', 'Connection Error', 'Is the server running?');
        }
    }

    initializeEncounterFromStart({ sessionData, caseKey, hints }) {
        this.sessionId = sessionData.session_id;
        this.session = sessionData.session;
        this.currentCase = caseKey;
        this.currentTrust = sessionData.initial_trust || 0.5;
        this.currentFrustration = 0.0;
        this.trustHistory = [this.currentTrust];
        this.frustrationHistory = [0.0];
        this.stateChangesLog = [];
        this.turnCount = 0;
        this.symptomsFound = 0;
        this.currentHints = hints || [];
        this.hintsUsed = 0;

        document.getElementById('patientName').textContent = sessionData.patient_name;
        document.getElementById('patientInitials').textContent = this.getInitials(sessionData.patient_name);
        document.getElementById('sessionInfo').textContent = `#${this.sessionId.substring(0, 8)}`;

        this.applyStateVisibility();
        this.updateTrustGauge(this.currentTrust);
        this.updateFrustrationGauge(0.0);

        document.getElementById('navTabs').style.display = 'none';
        this.showScreen('encounterScreen');
        this.addMessage('patient', sessionData.opening_statement);
        this.startTimer();
    }

    applyStateVisibility() {
        const trustGauge = document.getElementById('trustGaugeContainer');
        const frustrationGauge = document.getElementById('frustrationGaugeContainer');
        const nonverbalCues = document.getElementById('nonverbalCues');

        if (this.settings.stateVisibility === 'visible') {
            trustGauge?.classList.remove('hidden');
            frustrationGauge?.classList.remove('hidden');
            nonverbalCues?.classList.remove('hidden');
        } else {
            // In hidden mode, show only trust gauge (but not labeled)
            trustGauge?.classList.remove('hidden');
            frustrationGauge?.classList.add('hidden');
            nonverbalCues?.classList.add('hidden');
        }
    }

    // ================================
    // TRUST & FRUSTRATION GAUGES
    // ================================
    updateTrustGauge(trust) {
        this.currentTrust = trust;
        const percent = Math.round(trust * 100);
        const valueEl = document.getElementById('trustValue');
        const fillEl = document.getElementById('trustFill');
        if (valueEl) valueEl.textContent = `${percent}%`;
        if (fillEl) fillEl.style.width = `${percent}%`;
    }

    updateFrustrationGauge(frustration) {
        this.currentFrustration = frustration;
        const percent = Math.round(frustration * 100);
        const valueEl = document.getElementById('frustrationValue');
        const fillEl = document.getElementById('frustrationFill');
        if (valueEl) valueEl.textContent = `${percent}%`;
        if (fillEl) fillEl.style.width = `${percent}%`;
    }

    updateNonverbalCues(trust, frustration) {
        const eyeContactCue = document.getElementById('eyeContactCue');
        const postureCue = document.getElementById('postureCue');

        if (eyeContactCue) {
            const cueText = eyeContactCue.querySelector('.cue-text');
            const cueIcon = eyeContactCue.querySelector('.cue-icon');
            if (trust < 0.3) {
                cueText.textContent = 'Avoidant eye contact';
                cueIcon.dataset.tone = 'bad';
            } else if (trust > 0.7) {
                cueText.textContent = 'Good eye contact';
                cueIcon.dataset.tone = 'good';
            } else {
                cueText.textContent = 'Normal eye contact';
                cueIcon.dataset.tone = 'neutral';
            }
        }

        if (postureCue) {
            const cueText = postureCue.querySelector('.cue-text');
            const cueIcon = postureCue.querySelector('.cue-icon');
            if (frustration > 0.5) {
                cueText.textContent = 'Tense, closed posture';
                cueIcon.dataset.tone = 'bad';
            } else if (trust > 0.6) {
                cueText.textContent = 'Relaxed, open posture';
                cueIcon.dataset.tone = 'good';
            } else {
                cueText.textContent = 'Neutral posture';
                cueIcon.dataset.tone = 'neutral';
            }
        }
    }

    // ================================
    // MESSAGE HANDLING
    // ================================
    async sendMessage() {
        const input = document.getElementById('messageInput');
        const message = input?.value.trim();

        if (!message || !this.sessionId) return;

        // Sending ends dictation; otherwise the recogniser keeps listening and
        // writes the already-sent words back into the box.
        this.stopRecording(true);
        input.value = '';
        const sendBtn = document.getElementById('sendButton');
        if (sendBtn) sendBtn.disabled = true;

        this.addMessage('trainee', message);
        this.showTypingIndicator();

        try {
            const response = await this.apiPost('/api/session/turn', {
                session: this.session,
                trainee_utterance: message,
            });

            if (!response.ok) {
                const err = await response.json().catch(() => ({}));
                const failure = new Error(err.detail?.message || err.detail || 'Turn processing failed');
                if (response.status === 429) failure.retryAfter = err.detail?.retry_after ?? null;
                throw failure;
            }

            const data = await response.json();

            // The encounter state lives in this token — carry it to the next turn.
            this.session = data.session;

            this.hideTypingIndicator();
            this.addMessage('patient', data.patient_response, data.emotional_event);

            // Notify of discovered study
            const discoveredStudies = data.discovered_studies || (data.discovered_study ? [data.discovered_study] : []);
            if (discoveredStudies.length) {
                this.showToast('success', 'Study Ordered', `${discoveredStudies.join(', ')} results are now available in the Labs/Imaging tab.`);
                // If the modal is currently open, refresh it
                if (!document.getElementById('labsModalOverlay').classList.contains('hidden')) {
                    this.openLabsImaging();
                }
            }
            // A category was requested without naming a test
            if (data.unspecified_study_request) {
                const examples = data.unspecified_study_request === 'labs' ? 'a CBC or BMP' : 'an MRI or CT of the head';
                this.showToast('info', 'Preceptor', `Which ${data.unspecified_study_request} would you like? Name the specific test, such as ${examples}.`, 6000);
            }

            // Update turn count
            this.turnCount = data.turn_number;
            const turnEl = document.getElementById('turnCount');
            if (turnEl) turnEl.textContent = this.turnCount;

            // Log state changes
            if (data.state_changes) {
                this.stateChangesLog.push({
                    turn: this.turnCount,
                    question: message.substring(0, 40),
                    changes: data.state_changes,
                });
            }

            // Update trust
            if (data.state_changes?.trust?.new !== undefined) {
                const newTrust = data.state_changes.trust.new;
                const oldTrust = this.currentTrust;
                this.trustHistory.push(newTrust);
                this.updateTrustGauge(newTrust);

                // Show feedback on significant trust changes
                if (this.settings.stateVisibility === 'visible') {
                    if (newTrust - oldTrust > 0.05) {
                        this.showToast('success', 'Trust ↑', `+${((newTrust - oldTrust) * 100).toFixed(0)}%`);
                    } else if (oldTrust - newTrust > 0.05) {
                        this.showToast('warning', 'Trust ↓', `${((newTrust - oldTrust) * 100).toFixed(0)}%`);
                    }
                }
            }

            // Update frustration
            if (data.state_changes?.frustration?.new !== undefined) {
                const newFrustration = data.state_changes.frustration.new;
                this.frustrationHistory.push(newFrustration);
                this.updateFrustrationGauge(newFrustration);
            }

            // Update non-verbal cues
            if (this.settings.stateVisibility === 'visible') {
                this.updateNonverbalCues(this.currentTrust, this.currentFrustration);
            }

            // Symptom discovery notification
            if (data.state_changes?.newly_disclosed?.length > 0) {
                const symptoms = data.state_changes.newly_disclosed;
                this.symptomsFound += symptoms.length;
                const sympEl = document.getElementById('symptomsDiscovered');
                if (sympEl) sympEl.textContent = this.symptomsFound;

                symptoms.forEach(s => {
                    this.showToast('success', 'Finding', s.replace(/_/g, ' '));
                });
            }

            // Emotional event handling
            if (data.emotional_event === 'escalation') {
                this.showToast('error', 'Patient Upset', 'Acknowledge their concerns.');
            } else if (data.emotional_event === 'rapport_established') {
                this.showToast('success', 'Rapport Built', 'Patient trusts you more.');
            } else if (data.emotional_event === 'trust_breakdown') {
                this.showToast('error', 'Trust Lost', 'Patient may disengage.');
            }

            // Update debug panel
            if (this.debugMode) this.updateDebug(data);

        } catch (error) {
            console.error('Failed to process turn:', error);
            this.hideTypingIndicator();
            // The server issued no new token, so the encounter is unchanged:
            // take the unanswered message back out of the chat and let them resend.
            const chat = document.getElementById('chatMessages');
            if (chat?.lastElementChild?.classList.contains('trainee')) chat.lastElementChild.remove();
            if (input) input.value = message;
            if (error.retryAfter !== undefined) {
                this.waitOutRateLimit(message, error.retryAfter);
            } else {
                const detail = document.createElement('span');
                detail.textContent = error.message;
                this.addMessage('system', `No reply this time (${detail.innerHTML}). Your message is back in the box; press send to try again.`);
            }
        }

        if (sendBtn) sendBtn.disabled = false;
        input?.focus();
    }

    /**
     * The provider's free tier is rate limited for longer than the server will
     * wait. Short waits count down and resend automatically; long ones (a used
     * up daily allowance) explain what to do instead.
     */
    waitOutRateLimit(message, retryAfter) {
        const label = this.getProviderPreset().label;
        if (!retryAfter || retryAfter > 120) {
            const when = retryAfter ? ` in about ${Math.ceil(retryAfter / 60)} minutes` : ' later';
            this.addMessage('system', `${label}'s free limit is used up for now. Try again${when}, or switch provider in Settings. Your message is back in the box.`);
            return;
        }
        // Cap automatic resends per message so a spent daily limit can't loop
        this.rateLimitResends = this.lastRateLimitedMessage === message ? (this.rateLimitResends || 0) + 1 : 1;
        this.lastRateLimitedMessage = message;
        if (this.rateLimitResends > 3) {
            this.addMessage('system', `${label} is still rate limited. Try again in a few minutes, or switch provider in Settings. Your message is back in the box.`);
            return;
        }
        this.addMessage('system', '');
        const notice = document.getElementById('chatMessages')?.lastElementChild;
        const text = notice?.querySelector('.message-content');
        let remaining = Math.ceil(retryAfter);
        const tick = () => {
            if (text) text.textContent = `${label}'s free tier needs a short pause. Sending again in ${remaining}s…`;
            if (remaining-- > 0) return void setTimeout(tick, 1000);
            notice?.remove();
            const input = document.getElementById('messageInput');
            // Resend only if the trainee hasn't edited or sent something else meanwhile
            if (input && input.value === message) this.sendMessage();
        };
        tick();
    }

    addMessage(role, content, emotionalEvent = null) {
        const container = document.getElementById('chatMessages');
        if (!container) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = `message ${role}`;

        if (emotionalEvent) {
            messageDiv.classList.add(emotionalEvent);
        }

        let label = role === 'patient' ? 'Patient' : 'You';
        if (role === 'system') label = 'System';
        if (role === 'hint') label = 'Hint';

        // Strip leading/trailing quotes if present
        const cleanContent = content.replace(/^["']|["']$/g, '');

        messageDiv.innerHTML = `
            <div class="message-label">${label}</div>
            <div class="message-bubble">
                <div class="message-content">${cleanContent}</div>
            </div>
        `;

        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;
    }

    showTypingIndicator() {
        const container = document.getElementById('chatMessages');
        if (!container) return;

        const indicator = document.createElement('div');
        indicator.className = 'message patient typing-message';
        indicator.innerHTML = `
            <div class="message-bubble">
                <div class="typing-indicator">
                    <span></span><span></span><span></span>
                </div>
            </div>
        `;
        container.appendChild(indicator);
        container.scrollTop = container.scrollHeight;
    }

    hideTypingIndicator() {
        const indicator = document.querySelector('.typing-message');
        if (indicator) indicator.remove();
    }

    showHint() {
        if (!this.currentHints || this.currentHints.length === 0) {
            this.showToast('info', 'No Hints Available', 'This case doesn\'t have hints yet');
            return;
        }

        if (this.hintsUsed >= this.currentHints.length) {
            this.showToast('info', 'All Hints Used', `You've seen all ${this.currentHints.length} hints for this case`);
            return;
        }

        const hint = this.currentHints[this.hintsUsed];
        this.hintsUsed++;

        // Add hint as a special message
        const container = document.getElementById('chatMessages');
        if (!container) return;

        const messageDiv = document.createElement('div');
        messageDiv.className = 'message hint';
        messageDiv.innerHTML = `
            <div class="message-bubble">
                <div class="message-label">Hint ${this.hintsUsed}/${this.currentHints.length}</div>
                <div class="message-content">${hint}</div>
            </div>
        `;

        container.appendChild(messageDiv);
        container.scrollTop = container.scrollHeight;

        this.showToast('info', 'Hint Revealed', `${this.currentHints.length - this.hintsUsed} hints remaining`);
    }

    // ================================
    // TIMER
    // ================================
    startTimer() {
        this.startTime = Date.now();
        this.timerInterval = setInterval(() => {
            const elapsed = Math.floor((Date.now() - this.startTime) / 1000);
            const minutes = Math.floor(elapsed / 60);
            const seconds = elapsed % 60;
            const timerEl = document.getElementById('timer');
            if (timerEl) {
                timerEl.textContent = `${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
            }
        }, 1000);
    }

    stopTimer() {
        if (this.timerInterval) {
            clearInterval(this.timerInterval);
            this.timerInterval = null;
        }
    }

    // ================================
    // DEBUG
    // ================================
    toggleDebug() {
        this.debugMode = !this.debugMode;
        const panel = document.getElementById('debugPanel');
        if (panel) panel.classList.toggle('hidden', !this.debugMode);

        if (this.debugMode && this.sessionId) {
            this.fetchAndShowState();
        }
    }

    async fetchAndShowState() {
        try {
            const response = await this.apiPost('/api/session/state', { session: this.session });
            const state = await response.json();
            this.updateDebug({ state });
        } catch (error) {
            console.error('Failed to fetch state:', error);
        }
    }

    updateDebug(data) {
        const content = document.getElementById('debugContent');
        if (content) {
            content.innerHTML = `<pre>${JSON.stringify(data, null, 2)}</pre>`;
        }
    }

    // ================================
    // END ENCOUNTER & FEEDBACK
    // ================================
    async endEncounter() {
        this.stopTimer();

        // Fetch final state for feedback
        let finalState = null;
        try {
            const response = await this.apiPost('/api/session/state', { session: this.session });
            finalState = await response.json();
        } catch (e) {
            console.error('Failed to fetch final state:', e);
        }

        // Calculate performance
        const performance = this.calculatePerformance(finalState);

        // Update debrief metrics
        const finalTurns = document.getElementById('finalTurns');
        const finalSymptoms = document.getElementById('finalSymptoms');
        const finalTrust = document.getElementById('finalTrust');
        if (finalTurns) finalTurns.textContent = this.turnCount;
        if (finalSymptoms) finalSymptoms.textContent = this.symptomsFound;
        if (finalTrust) finalTrust.textContent = Math.round(this.currentTrust * 100) + '%';

        // Set grade
        if (this.settings.showGrade) {
            this.setGrade(performance.grade);
        }

        // Generate feedback
        this.generateFeedback(performance, finalState);

        // Show state reveal if in debrief mode
        if (this.settings.stateVisibility === 'debrief') {
            this.showStateReveal();
        }

        // Show timeline if enabled
        const trustTrajectory = document.getElementById('trustTrajectory');
        if (trustTrajectory) {
            trustTrajectory.style.display = this.settings.showTimeline ? 'block' : 'none';
        }

        // Show nav tabs again
        const navTabs = document.getElementById('navTabs');
        if (navTabs) navTabs.style.display = 'flex';

        this.showScreen('debriefScreen');
        setTimeout(() => this.renderTrustChart(), 100);
    }

    calculatePerformance(finalState) {
        const totalSymptoms = finalState?.clinical?.total_symptoms || 7;
        const disclosedPercent = this.symptomsFound / totalSymptoms;
        const finalTrust = this.currentTrust;
        const avgTrust = this.trustHistory.reduce((a, b) => a + b, 0) / this.trustHistory.length;
        const efficiency = Math.max(0, 1 - (this.turnCount / 20));

        // Weighted score
        const score = (disclosedPercent * 0.4) + (finalTrust * 0.3) + (avgTrust * 0.2) + (efficiency * 0.1);

        let grade;
        if (score >= 0.9) grade = 'A+';
        else if (score >= 0.85) grade = 'A';
        else if (score >= 0.8) grade = 'A-';
        else if (score >= 0.75) grade = 'B+';
        else if (score >= 0.7) grade = 'B';
        else if (score >= 0.65) grade = 'B-';
        else if (score >= 0.6) grade = 'C+';
        else if (score >= 0.55) grade = 'C';
        else if (score >= 0.5) grade = 'C-';
        else grade = 'D';

        return { score, grade, disclosedPercent, finalTrust, avgTrust, efficiency, totalSymptoms };
    }

    setGrade(grade) {
        const gradeEl = document.getElementById('performanceGrade');
        if (!gradeEl) return;

        const letterEl = gradeEl.querySelector('.grade-letter');
        if (letterEl) letterEl.textContent = grade;

        // Color based on grade
        const tone = grade.startsWith('A') ? '--good' : grade.startsWith('B') ? '--accent'
            : grade.startsWith('C') ? '--caution' : '--bad';
        gradeEl.style.background = `var(${tone})`;
        gradeEl.style.color = 'var(--surface)';
    }

    generateFeedback(performance, finalState) {
        const strengths = [];
        const improvements = [];
        const missed = [];

        // Analyze strengths
        if (performance.finalTrust >= 0.7) {
            strengths.push('Excellent rapport - patient felt heard');
        }
        if (performance.disclosedPercent >= 0.6) {
            strengths.push('Gathered comprehensive history');
        }
        if (this.turnCount <= 10 && this.symptomsFound >= 3) {
            strengths.push('Efficient questioning technique');
        }
        if (this.frustrationHistory.every(f => f < 0.4)) {
            strengths.push('Avoided patient frustration');
        }

        // Analyze improvements
        if (performance.finalTrust < 0.5) {
            improvements.push('Build more rapport early in encounter');
        }
        if (performance.disclosedPercent < 0.5) {
            improvements.push('Use open-ended questions to elicit more symptoms');
        }
        if (this.frustrationHistory.some(f => f > 0.5)) {
            improvements.push('Watch for signs of patient frustration');
        }

        // Missed symptoms
        if (this.settings.showMissed) {
            (finalState?.clinical?.undisclosed || []).forEach(s => missed.push(s.replace(/_/g, ' ')));
        }

        // Update UI
        const strengthsList = document.getElementById('strengthsList');
        const improvementsList = document.getElementById('improvementsList');
        const missedList = document.getElementById('missedList');

        if (strengthsList) {
            strengthsList.innerHTML = strengths.length > 0
                ? strengths.map(s => `<li>${s}</li>`).join('')
                : '<li>Keep practicing!</li>';
        }

        if (improvementsList) {
            improvementsList.innerHTML = improvements.length > 0
                ? improvements.map(s => `<li>${s}</li>`).join('')
                : '<li>Great work!</li>';
        }

        if (missedList) {
            const missedCard = document.querySelector('.feedback-card.missed');
            if (this.settings.showMissed && missed.length > 0) {
                missedList.innerHTML = missed.map(s => `<li>${s}</li>`).join('');
                if (missedCard) missedCard.style.display = 'block';
            } else if (missedCard) {
                missedCard.style.display = 'none';
            }
        }
    }

    showStateReveal() {
        const reveal = document.getElementById('stateReveal');
        const timeline = document.getElementById('stateTimeline');
        if (!reveal || !timeline) return;

        reveal.classList.remove('hidden');

        const events = this.stateChangesLog.slice(0, 6).map(log => {
            const trustDelta = log.changes?.trust?.delta || 0;
            const deltaClass = trustDelta >= 0 ? 'positive' : 'negative';
            const deltaText = trustDelta >= 0 ? `+${(trustDelta * 100).toFixed(0)}%` : `${(trustDelta * 100).toFixed(0)}%`;

            return `
                <div class="state-event">
                    <span class="state-event-turn">Turn ${log.turn}</span>
                    <span class="state-event-content">${log.question}...</span>
                    <span class="state-event-delta ${deltaClass}">${deltaText}</span>
                </div>
            `;
        }).join('');

        timeline.innerHTML = events || '<p>No state changes recorded.</p>';
    }

    // ================================
    // NAVIGATION
    // ================================
    showScreen(screenId) {
        document.querySelectorAll('.screen').forEach(s => s.classList.add('hidden'));
        const screen = document.getElementById(screenId);
        if (screen) screen.classList.remove('hidden');
        // Keep the nav highlight in sync when a screen is opened programmatically
        document.querySelectorAll('.nav-tab').forEach(t =>
            t.classList.toggle('active', t.dataset.screen === screenId));
    }

    resetToHome() {
        this.sessionId = null;
        this.session = null;
        this.currentCase = null;
        this.turnCount = 0;
        this.symptomsFound = 0;
        this.currentTrust = 0.5;
        this.currentFrustration = 0.0;
        this.trustHistory = [0.5];
        this.frustrationHistory = [0.0];
        this.stateChangesLog = [];
        this.ragPreviewCase = null;
        this.stopTimer();

        // Reset UI elements
        const chatMessages = document.getElementById('chatMessages');
        const turnCount = document.getElementById('turnCount');
        const symptomsDiscovered = document.getElementById('symptomsDiscovered');
        const timer = document.getElementById('timer');

        if (chatMessages) chatMessages.innerHTML = '';
        if (turnCount) turnCount.textContent = '0';
        if (symptomsDiscovered) symptomsDiscovered.textContent = '0';
        if (timer) timer.textContent = '00:00';

        this.updateTrustGauge(0.5);
        this.updateFrustrationGauge(0.0);

        const ragPreviewCard = document.getElementById('ragPreviewCard');
        const ragStartBtn = document.getElementById('ragStartBtn');
        if (ragPreviewCard) ragPreviewCard.classList.add('hidden');
        if (ragStartBtn) ragStartBtn.disabled = true;

        // Reset state reveal
        document.getElementById('stateReveal')?.classList.add('hidden');

        // Show nav tabs
        const navTabs = document.getElementById('navTabs');
        if (navTabs) navTabs.style.display = 'flex';

        // Activate Cases tab
        document.querySelectorAll('.nav-tab').forEach(t => t.classList.remove('active'));
        document.querySelector('.nav-tab[data-screen="caseSelectionScreen"]')?.classList.add('active');

        this.showScreen('caseSelectionScreen');
    }

    async showTranscript() {
        if (!this.sessionId) {
            this.showToast('warning', 'No Session', 'Please start a case to view the transcript.');
            return;
        }
        try {
            const response = await this.apiPost('/api/session/transcript', { session: this.session });
            if (!response.ok) {
                let errData;
                try { errData = await response.json(); } catch (e) { }
                throw new Error((errData && errData.detail) || `HTTP error ${response.status}`);
            }
            const data = await response.json();

            const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({
                '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;'
            }[char]));
            const transcriptHtml = data.transcript.map(t => {
                const sources = t.role === 'patient' ? (t.rag_sources || []) : [];
                const sourcesHtml = sources.length ? `
                    <details class="transcript-sources">
                        <summary>Show sources (${sources.length} excerpt${sources.length === 1 ? '' : 's'})</summary>
                        <p class="sources-note">Retrieved reference excerpts. Match scores indicate search similarity, not confidence.</p>
                        <ol class="transcript-source-list">
                            ${sources.map(source => {
                                let sourceUrl = '';
                                try {
                                    const url = new URL(source.source_url);
                                    if (url.protocol === 'https:' || url.protocol === 'http:') sourceUrl = url.href;
                                } catch (_) { /* Older transcripts may not include URLs. */ }
                                const title = escapeHtml(source.source || 'Reference');
                                const score = typeof source.relevance === 'number' && Number.isFinite(source.relevance)
                                    ? `<span class="source-score">Match score: ${source.relevance.toFixed(3)}</span>` : '';
                                return `
                                    <li class="transcript-source">
                                        <div class="source-heading">
                                            <span class="source-title">${sourceUrl ? `<a href="${escapeHtml(sourceUrl)}" target="_blank" rel="noopener noreferrer">${title}</a>` : title}</span>
                                            ${score}
                                        </div>
                                        <p class="source-excerpt">${escapeHtml(source.content)}</p>
                                        ${sourceUrl ? `<a class="source-full-link" href="${escapeHtml(sourceUrl)}" target="_blank" rel="noopener noreferrer">View full source ↗</a>` : ''}
                                    </li>
                                `;
                            }).join('')}
                        </ol>
                    </details>
                ` : '';
                return `<div class="transcript-turn"><p><strong>${escapeHtml(t.role)}:</strong> ${escapeHtml(t.content)}</p>${sourcesHtml}</div>`;
            }).join('');

            const newWindow = window.open('', 'Transcript', 'width=600,height=800');
            newWindow.document.write(`
                <!doctype html>
                <html lang="en">
                <head>
                    <meta charset="utf-8">
                    <meta name="viewport" content="width=device-width, initial-scale=1">
                    <title>Encounter Transcript</title>
                    <style>
                        body { font-family: Georgia, 'Times New Roman', serif; padding: 2rem; max-width: 640px; margin: 0 auto; background: #fff; color: #1b1e22; }
                        h1 { font-weight: 500; }
                        .transcript-turn { margin-bottom: 1.5rem; }
                        .transcript-sources { font-family: system-ui, sans-serif; font-size: 0.875rem; line-height: 1.5; color: #545963; }
                        .transcript-sources summary { cursor: pointer; color: #374151; }
                        .sources-note { margin: 0.75rem 0; font-size: 0.8rem; }
                        .transcript-source-list { margin: 0; padding-left: 1.5rem; }
                        .transcript-source { padding: 0.875rem; margin: 0.5rem 0; border: 1px solid #e2dfd7; border-radius: 6px; background: #fafaf8; }
                        .source-heading { display: flex; flex-wrap: wrap; align-items: baseline; gap: 0.25rem 1rem; }
                        .source-title { font-weight: 600; overflow-wrap: anywhere; }
                        .source-title a { color: #245678; text-underline-offset: 3px; }
                        .source-full-link { display: inline-block; margin-top: 0.75rem; color: #245678; text-underline-offset: 3px; }
                        .source-score { font-size: 0.75rem; color: #6b7280; white-space: nowrap; }
                        .transcript-source .source-excerpt { margin: 0.5rem 0 0; line-height: 1.6; overflow-wrap: anywhere; }
                        p { margin-bottom: 1em; line-height: 1.6; }
                        strong { font-family: system-ui, sans-serif; font-size: 0.75rem; letter-spacing: 0.06em; text-transform: uppercase; color: #7b8089; }
                    </style>
                </head>
                <body>
                    <h1>Encounter Transcript</h1>
                    <p><strong>Case:</strong> ${escapeHtml(data.case_id)}</p>
                    <p><strong>Diagnosis:</strong> ${escapeHtml(data.diagnosis)}</p>
                    <hr style="border: 0; border-top: 1px solid #e2dfd7; margin: 2rem 0;">
                    ${transcriptHtml}
                </body>
                </html>
            `);
            newWindow.document.close();
        } catch (error) {
            console.error('Failed to get transcript:', error);
            this.showToast('error', 'Error', 'Failed to load transcript');
        }
    }

    getInitials(name) {
        return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
    }

    renderTrustChart() {
        const canvas = document.getElementById('trustChart');
        if (!canvas) return;

        const ctx = canvas.getContext('2d');
        const width = canvas.width = canvas.offsetWidth;
        const height = canvas.height = 150;

        ctx.clearRect(0, 0, width, height);

        if (this.trustHistory.length < 2) return;

        const css = getComputedStyle(document.documentElement);
        const accent = css.getPropertyValue('--accent').trim();
        const rule = css.getPropertyValue('--rule').trim();

        // Draw grid
        ctx.strokeStyle = rule;
        ctx.lineWidth = 1;
        for (let y = 0; y <= height; y += height / 4) {
            ctx.beginPath();
            ctx.moveTo(0, y);
            ctx.lineTo(width, y);
            ctx.stroke();
        }

        const stepX = width / (this.trustHistory.length - 1);

        // Draw line
        ctx.strokeStyle = accent;
        ctx.lineWidth = 2;
        ctx.lineCap = 'round';
        ctx.lineJoin = 'round';
        ctx.beginPath();
        this.trustHistory.forEach((trust, i) => {
            const x = i * stepX;
            const y = height - (trust * height);
            if (i === 0) ctx.moveTo(x, y);
            else ctx.lineTo(x, y);
        });
        ctx.stroke();

        // Draw points
        ctx.fillStyle = accent;
        this.trustHistory.forEach((trust, i) => {
            const x = i * stepX;
            const y = height - (trust * height);
            ctx.beginPath();
            ctx.arc(x, y, 3, 0, Math.PI * 2);
            ctx.fill();
        });
    }

    // ================================
    // VOICE INPUT
    // ================================
    // Uses the browser's own speech recognition, so it needs no server-side
    // transcription service or API key. Text streams into the message box,
    // where the trainee can edit it before sending.
    startRecording() {
        if (!this.settings.enableMic || this.isRecording || !SpeechRecognitionImpl) return;

        const input = document.getElementById('messageInput');
        const micButton = document.getElementById('micButton');
        const prefix = input?.value ? input.value.replace(/\s*$/, ' ') : '';
        let finalText = '';

        const recognition = new SpeechRecognitionImpl();
        recognition.lang = navigator.language || 'en-US';
        recognition.continuous = true;
        recognition.interimResults = true;

        // Rebuild from the full result list each time rather than appending,
        // so a result the browser re-delivers is not typed twice.
        recognition.onresult = (event) => {
            if (recognition.discarded) return;
            let interim = '';
            finalText = '';
            for (let i = 0; i < event.results.length; i++) {
                const transcript = event.results[i][0].transcript;
                if (event.results[i].isFinal) finalText += transcript;
                else interim += transcript;
            }
            if (input) input.value = prefix + finalText + interim;
        };

        recognition.onerror = (event) => {
            if (event.error === 'not-allowed' || event.error === 'service-not-allowed') {
                this.showToast('error', 'Microphone blocked', 'Allow microphone access for this site to dictate.');
            } else if (event.error !== 'no-speech' && event.error !== 'aborted') {
                this.showToast('error', 'Dictation stopped', event.error);
            }
        };

        recognition.onend = () => {
            this.isRecording = false;
            this.recognition = null;
            if (micButton) {
                micButton.classList.remove('recording');
                micButton.title = 'Dictate';
            }
            if (this.settings.autoSend && finalText.trim() && !recognition.discarded) this.sendMessage();
            else input?.focus();
        };

        recognition.start();
        this.recognition = recognition;
        this.isRecording = true;
        if (micButton) {
            micButton.classList.add('recording');
            micButton.title = 'Stop dictating';
        }
    }

    /**
     * discard: the dictated text has already been sent, so drop any results
     * still in flight instead of writing them back into the cleared box.
     */
    stopRecording(discard = false) {
        if (!this.recognition) return;
        if (discard) this.recognition.discarded = true;
        this.recognition.stop();
    }
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    window.app = new NeuroSim();
});
