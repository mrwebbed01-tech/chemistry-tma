/**
 * ALP — Main Application
 * SPA Router + Telegram WebApp + Screen Management
 * Premium Visual Edition
 */

// Telegram WebApp SDK
const tg = window.Telegram?.WebApp;
let TG_USER_ID = null;
let TG_USER_NAME = '';
let currentUser = null;

// ==========================================
// Splash Particles
// ==========================================
function createSplashParticles() {
    const container = document.getElementById('splash-particles');
    if (!container) return;

    const symbols = ['⚛', '🧪', '⚗', '🔬', '💎', '✨', '🧬', '⚡'];
    const colors = ['#6c63ff', '#a78bfa', '#60a5fa', '#4ade80', '#fbbf24', '#f472b6'];

    for (let i = 0; i < 20; i++) {
        const particle = document.createElement('div');
        particle.className = 'splash-particle';
        particle.textContent = symbols[Math.floor(Math.random() * symbols.length)];
        particle.style.cssText = `
            left: ${Math.random() * 100}%;
            font-size: ${10 + Math.random() * 18}px;
            color: ${colors[Math.floor(Math.random() * colors.length)]};
            animation-duration: ${3 + Math.random() * 5}s;
            animation-delay: ${Math.random() * 3}s;
            filter: blur(${Math.random() > 0.7 ? '1px' : '0px'});
        `;
        container.appendChild(particle);
    }
}

// ==========================================
// Инициализация
// ==========================================
document.addEventListener('DOMContentLoaded', async () => {
    // Init particles
    createSplashParticles();

    // Init Telegram
    if (tg) {
        tg.ready();
        tg.expand();
        TG_USER_ID = tg.initDataUnsafe?.user?.id || null;
        TG_USER_NAME = tg.initDataUnsafe?.user?.first_name || '';

        // Применяем тему Telegram
        if (tg.colorScheme === 'light') {
            document.documentElement.setAttribute('data-theme', 'light');
        }
    }

    // Для тестирования без Telegram
    if (!TG_USER_ID) {
        TG_USER_ID = 12345678;
        TG_USER_NAME = 'TestUser';
    }

    // Показываем splash на 2.5 секунды
    setTimeout(async () => {
        document.getElementById('splash').classList.add('hide');
        setTimeout(() => {
            document.getElementById('splash').style.display = 'none';
            initApp();
        }, 800);
    }, 2500);
});

async function initApp() {
    try {
        currentUser = await api.getUser(TG_USER_ID);

        if (!currentUser.is_approved) {
            showScreen('waiting');
        } else {
            // Применяем сохранённые настройки
            if (currentUser.theme) {
                document.documentElement.setAttribute('data-theme', currentUser.theme);
            }
            showScreen('menu');
        }
    } catch (err) {
        // Пользователь не найден — показываем регистрацию
        showScreen('registration');
    }
}

// ==========================================
// Навигация (SPA Router)
// ==========================================
function showScreen(screenId) {
    document.querySelectorAll('.screen').forEach(s => s.classList.remove('active'));
    const screen = document.getElementById('screen-' + screenId);
    if (screen) {
        screen.classList.add('active');
        // Загружаем данные экрана
        if (screenId === 'menu') renderMenu();
        if (screenId === 'profile') renderProfile();
        if (screenId === 'subjects') loadSubjects();
        if (screenId === 'analytics') loadAnalytics();
        if (screenId === 'settings') renderSettings();
        if (screenId === 'lab') renderLab();
    }
}

// ==========================================
// Skeleton Loading Helpers
// ==========================================
function showSkeleton(containerId, count = 3) {
    const container = document.getElementById(containerId);
    let html = '';
    for (let i = 0; i < count; i++) {
        html += `<div class="skeleton skeleton-card" style="animation-delay: ${i * 0.1}s"></div>`;
    }
    container.innerHTML = html;
}

function showAnalyticsSkeleton(containerId) {
    const container = document.getElementById(containerId);
    container.innerHTML = `
        <div class="skeleton skeleton-circle"></div>
        <div class="skeleton skeleton-text" style="margin: 0 auto; width: 60%;"></div>
        <div class="skeleton skeleton-text short" style="margin: 8px auto;"></div>
        <div class="skeleton skeleton-card" style="margin-top: 16px;"></div>
        <div class="skeleton skeleton-card"></div>
    `;
}

// ==========================================
// Регистрация
// ==========================================
async function handleRegister() {
    const fullName = document.getElementById('reg-fullname').value.trim();
    const className = document.getElementById('reg-class').value.trim();
    const username = document.getElementById('reg-username').value.trim();

    // Скрыть старые ошибки
    document.querySelectorAll('.error-text').forEach(e => e.style.display = 'none');

    // Валидация
    let hasError = false;
    if (!fullName) { showError('err-fullname'); hasError = true; }
    if (!className) { showError('err-class'); hasError = true; }
    if (!username) { showError('err-username'); hasError = true; }
    if (hasError) return;

    try {
        const result = await api.register(TG_USER_ID, username, fullName, className);
        currentUser = await api.getUser(TG_USER_ID);
        showScreen('waiting');
        showToast('Заявка отправлена на модерацию!');
    } catch (err) {
        if (err.message === 'already_registered') {
            showToast('Вы уже зарегистрированы');
            initApp();
        } else {
            showToast('Ошибка регистрации: ' + err.message);
        }
    }
}

function showError(id) {
    document.getElementById(id).style.display = 'block';
}

// ==========================================
// Меню
// ==========================================
function renderMenu() {
    const greeting = document.getElementById('menu-greeting');
    const name = currentUser?.username || currentUser?.full_name || TG_USER_NAME || 'Ученик';
    greeting.textContent = `Привет, ${name}! 👋`;
}

// ==========================================
// Профиль
// ==========================================
function renderProfile() {
    if (!currentUser) return;
    document.getElementById('profile-avatar-text').textContent = (currentUser.full_name || '?')[0].toUpperCase();
    document.getElementById('profile-name').textContent = currentUser.full_name || '—';
    document.getElementById('profile-uid').textContent = currentUser.uid || 'ALP-????';
    document.getElementById('profile-class').textContent = currentUser.class_name || '—';
    document.getElementById('profile-username').textContent = currentUser.username || '—';
}

async function changeUsername() {
    const newName = prompt('Введи новый ник:');
    if (newName && newName.trim()) {
        await api.updateUser(TG_USER_ID, { username: newName.trim() });
        currentUser = await api.getUser(TG_USER_ID);
        renderProfile();
        showToast('Ник обновлён!');
    }
}

// ==========================================
// Предметы
// ==========================================
async function loadSubjects() {
    showSkeleton('subjects-list', 4);

    try {
        const subjects = await api.getSubjects();
        const container = document.getElementById('subjects-list');
        container.innerHTML = '';
        subjects.forEach((s, i) => {
            const locked = !s.is_active;
            const div = document.createElement('div');
            div.className = `card card-clickable subject-card ${locked ? 'locked' : ''}`;
            div.style.animationDelay = `${i * 0.06}s`;
            div.innerHTML = `
                <div class="subject-icon">${s.icon}</div>
                <div class="subject-info">
                    <h3>${s.name}</h3>
                    <p>${locked ? 'Скоро' : 'Нажми чтобы открыть'}</p>
                </div>
            `;
            if (!locked) div.onclick = () => loadLessons(s.id, s.name);
            container.appendChild(div);
        });
    } catch (err) {
        document.getElementById('subjects-list').innerHTML = '<p style="color:var(--danger)">Ошибка загрузки</p>';
    }
}

// ==========================================
// Уроки
// ==========================================
async function loadLessons(subjectId, subjectName) {
    showScreen('lessons');
    document.getElementById('lessons-title').textContent = subjectName;
    showSkeleton('lessons-list', 3);

    try {
        const lessons = await api.getLessons(subjectId);
        const container = document.getElementById('lessons-list');
        container.innerHTML = '';
        lessons.forEach((l, i) => {
            const div = document.createElement('div');
            div.className = 'card card-clickable lesson-card';
            div.style.animationDelay = `${i * 0.06}s`;
            div.innerHTML = `
                <div class="lesson-num">${i + 1}</div>
                <div class="lesson-info">
                    <h3>${l.title}</h3>
                    <p>${l.description.substring(0, 60)}...</p>
                </div>
            `;
            div.onclick = () => loadLesson(l.id);
            container.appendChild(div);
        });
    } catch (err) {
        document.getElementById('lessons-list').innerHTML = '<p style="color:var(--danger)">Ошибка загрузки</p>';
    }
}

// ==========================================
// Страница урока
// ==========================================
let currentLessonId = null;
let currentQuestions = [];

async function loadLesson(lessonId) {
    showScreen('lesson');
    const container = document.getElementById('lesson-content');
    container.innerHTML = '<div class="loading-spinner">Загружаем урок...</div>';

    try {
        const lesson = await api.getLesson(lessonId);
        currentLessonId = lessonId;
        currentQuestions = lesson.questions || [];

        container.innerHTML = `
            <h2 class="title">${lesson.title}</h2>
            <p style="color:var(--text-secondary); margin: 12px 0; line-height: 1.6; font-size: 0.9rem;">
                ${lesson.description}
            </p>
            ${lesson.video_url ? `
                <a href="${lesson.video_url}" target="_blank" class="btn-video">
                    ▶ Смотреть видеоурок
                </a>
            ` : `<div class="btn-video" style="opacity:0.5; cursor: default;">
                    ▶ Видеоурок скоро будет добавлен
                </div>`}
            <button class="btn btn-primary" onclick="startQuiz()" style="margin-top: 12px;">
                📝 Сдать тест
            </button>
        `;
    } catch (err) {
        container.innerHTML = '<p style="color:var(--danger)">Ошибка загрузки урока</p>';
    }
}

// ==========================================
// Квиз
// ==========================================
let quizIndex = 0;
let quizScore = 0;

function startQuiz() {
    if (currentQuestions.length === 0) {
        showToast('Нет вопросов для теста');
        return;
    }
    quizIndex = 0;
    quizScore = 0;
    showScreen('quiz');
    renderQuestion();
}

function renderQuestion() {
    const q = currentQuestions[quizIndex];
    const total = currentQuestions.length;

    // Прогресс
    const pct = ((quizIndex) / total) * 100;
    document.getElementById('quiz-progress-bar').style.width = pct + '%';
    document.getElementById('quiz-counter').textContent = `${quizIndex + 1} / ${total}`;

    // Вопрос
    document.getElementById('quiz-question').textContent = q.text;

    // Варианты
    const optContainer = document.getElementById('quiz-options');
    optContainer.innerHTML = '';
    q.options.forEach((opt, i) => {
        const btn = document.createElement('button');
        btn.className = 'quiz-option';
        btn.textContent = opt;
        btn.onclick = () => answerQuestion(i, q.correct_index);
        optContainer.appendChild(btn);
    });
}

function answerQuestion(selected, correct) {
    const options = document.querySelectorAll('.quiz-option');
    options.forEach((btn, i) => {
        btn.classList.add('disabled');
        if (i === correct) btn.classList.add('correct');
        if (i === selected && i !== correct) btn.classList.add('wrong');
    });

    if (selected === correct) quizScore++;

    // Haptic feedback
    if (tg?.HapticFeedback) {
        if (selected === correct) {
            tg.HapticFeedback.notificationOccurred('success');
        } else {
            tg.HapticFeedback.notificationOccurred('error');
        }
    }

    // Следующий вопрос через 1.2 секунды
    setTimeout(() => {
        quizIndex++;
        if (quizIndex < currentQuestions.length) {
            renderQuestion();
        } else {
            finishQuiz();
        }
    }, 1200);
}

async function finishQuiz() {
    const total = currentQuestions.length;
    const pct = Math.round((quizScore / total) * 100);

    // Отправляем результат на сервер
    try {
        await api.submitQuiz(TG_USER_ID, currentLessonId, quizScore, total);
        currentUser = await api.getUser(TG_USER_ID);
    } catch (err) {
        console.error('Quiz submit error:', err);
    }

    // Конфетти при хорошем результате
    if (pct >= 80) {
        createConfetti();
    }

    // Показываем результат
    document.getElementById('quiz-progress-bar').style.width = '100%';
    document.getElementById('quiz-counter').textContent = 'Готово!';
    document.getElementById('quiz-question').textContent = '';
    document.getElementById('quiz-options').innerHTML = `
        <div class="quiz-result">
            <div class="quiz-result-emoji">${pct >= 80 ? '🎉' : pct >= 60 ? '👍' : '💪'}</div>
            <h2 class="title">Результат: ${quizScore} из ${total}</h2>
            <p class="subtitle" style="margin-top: 8px;">${pct}% правильных ответов</p>
            <p style="color: var(--text-secondary); font-size: 0.85rem; margin-bottom: 24px;">
                ${pct >= 80 ? 'Отлично! Ты хорошо усвоил материал!' : pct >= 60 ? 'Неплохо! Но есть куда расти.' : 'Стоит повторить урок и попробовать ещё раз.'}
            </p>
            <button class="btn btn-primary" onclick="showScreen('menu')" style="margin-bottom:10px">
                На главную
            </button>
            <button class="btn btn-secondary" onclick="showScreen('analytics')">
                📊 Посмотреть аналитику
            </button>
        </div>
    `;
}

// ==========================================
// Confetti Effect
// ==========================================
function createConfetti() {
    const container = document.createElement('div');
    container.className = 'confetti-container';
    document.body.appendChild(container);

    const colors = ['#6c63ff', '#a78bfa', '#4ade80', '#fbbf24', '#f472b6', '#60a5fa', '#ef4444'];
    const shapes = ['■', '●', '▲', '◆'];

    for (let i = 0; i < 60; i++) {
        const piece = document.createElement('div');
        piece.className = 'confetti';
        piece.textContent = shapes[Math.floor(Math.random() * shapes.length)];
        piece.style.cssText = `
            left: ${Math.random() * 100}%;
            top: -10px;
            color: ${colors[Math.floor(Math.random() * colors.length)]};
            font-size: ${6 + Math.random() * 10}px;
            animation-duration: ${1.5 + Math.random() * 2}s;
            animation-delay: ${Math.random() * 0.5}s;
        `;
        container.appendChild(piece);
    }

    // Haptic
    if (tg?.HapticFeedback) {
        tg.HapticFeedback.notificationOccurred('success');
    }

    // Убираем через 4 секунды
    setTimeout(() => container.remove(), 4000);
}

// ==========================================
// AI Аналитика
// ==========================================
async function loadAnalytics() {
    showAnalyticsSkeleton('analytics-content');

    try {
        const data = await api.getAnalytics(TG_USER_ID);
        const chemLevel = data.knowledge?.['Химия'] || 0;
        const pct = Math.round(chemLevel * 100);

        let html = `
            <div class="analytics-score">
                <div class="score-circle" style="--score-pct: ${pct}%">
                    <div class="score-circle-inner">
                        <div class="score-value">${pct}%</div>
                        <div class="score-label">Химия</div>
                    </div>
                </div>
                <p style="color:var(--text-secondary); font-size:0.85rem; margin-top:8px;">
                    Средний балл: ${data.average_score}% | Тестов: ${data.total_tests}
                </p>
            </div>
        `;

        // AI-мотивация
        if (data.ai_motivation) {
            html += `<div class="ai-motivation">${data.ai_motivation}</div>`;
        }

        // AI-резюме
        if (data.ai_summary) {
            html += `
                <div class="ai-card">
                    <div class="ai-card-header">🤖 AI-анализ</div>
                    <div class="ai-card-body">${data.ai_summary}</div>
                </div>
            `;
        }

        // AI-рекомендации
        if (data.ai_recommendations && data.ai_recommendations.length > 0) {
            html += '<div class="ai-card"><div class="ai-card-header">💡 Рекомендации</div><div class="ai-card-body"><ul>';
            data.ai_recommendations.forEach(rec => {
                html += `<li>${rec}</li>`;
            });
            html += '</ul></div></div>';
        }

        if (data.weak_lessons.length > 0) {
            html += '<div class="section-title" style="color:var(--danger); margin-top: 16px;">⚠ Слабые темы</div>';
            data.weak_lessons.forEach(l => {
                html += `<div class="history-item">
                    <span class="history-title">${l.lesson_title}</span>
                    <span class="history-score bad">${l.percentage}%</span>
                </div>`;
            });
        }

        if (data.history.length > 0) {
            html += '<div class="section-title" style="margin-top:20px;">📋 История тестов</div>';
            data.history.slice(-10).reverse().forEach(h => {
                const cls = h.percentage >= 80 ? 'good' : h.percentage >= 60 ? 'mid' : 'bad';
                html += `<div class="history-item">
                    <span class="history-title">${h.lesson_title}</span>
                    <span class="history-score ${cls}">${h.score}/${h.max_score}</span>
                </div>`;
            });
        }

        if (data.total_tests === 0) {
            html += '<p style="text-align:center; color:var(--text-muted); margin-top:20px;">Пройди хотя бы один тест, чтобы увидеть аналитику</p>';
        }

        document.getElementById('analytics-content').innerHTML = html;
    } catch (err) {
        document.getElementById('analytics-content').innerHTML = '<p style="color:var(--danger)">Ошибка загрузки аналитики</p>';
    }
}

// ==========================================
// Настройки
// ==========================================
function renderSettings() {
    const theme = currentUser?.theme || 'dark';
    const lang = currentUser?.language || 'ru';

    // Theme toggle
    const toggle = document.getElementById('theme-toggle');
    toggle.classList.toggle('active', theme === 'dark');

    // Language buttons
    document.querySelectorAll('.lang-btn').forEach(btn => {
        btn.classList.toggle('active', btn.dataset.lang === lang);
    });
}

function toggleTheme() {
    const toggle = document.getElementById('theme-toggle');
    toggle.classList.toggle('active');
    const isDark = toggle.classList.contains('active');
    const newTheme = isDark ? 'dark' : 'light';
    document.documentElement.setAttribute('data-theme', newTheme);
    api.updateUser(TG_USER_ID, { theme: newTheme });
    if (currentUser) currentUser.theme = newTheme;

    // Haptic
    if (tg?.HapticFeedback) {
        tg.HapticFeedback.impactOccurred('light');
    }
}

function setLanguage(lang) {
    document.querySelectorAll('.lang-btn').forEach(b => b.classList.remove('active'));
    event.target.classList.add('active');
    api.updateUser(TG_USER_ID, { language: lang });
    if (currentUser) currentUser.language = lang;
    showToast(lang === 'ru' ? 'Язык: Русский' : 'Language: English');
}

// ==========================================
// Лаборатория (премиум)
// ==========================================
const ELEMENT_COLORS = {
    'Na': '#fbbf24', 'Cl': '#4ade80', 'H': '#60a5fa', 'O': '#ef4444',
    'Fe': '#a0a0b8', 'S': '#a78bfa', 'Ca': '#f0f0f5', 'K': '#fb923c'
};

const LAB_REACTIONS = {
    'Na+Cl': { result: 'NaCl', desc: 'Натрий бурно реагирует с хлором, образуя поваренную соль (NaCl). Реакция сопровождается яркой вспышкой.', color: '#fbbf24' },
    'H+O': { result: 'H₂O', desc: 'Водород горит в кислороде с образованием воды. Это экзотермическая реакция с выделением большого количества энергии.', color: '#60a5fa' },
    'Fe+S': { result: 'FeS', desc: 'Железо реагирует с серой при нагревании, образуя сульфид железа — чёрное вещество с металлическим блеском.', color: '#a78bfa' },
    'Ca+O': { result: 'CaO', desc: 'Кальций горит в кислороде с ярким белым пламенем, образуя оксид кальция (негашёную известь).', color: '#f0f0f0' },
    'K+O': { result: 'K₂O', desc: 'Калий мгновенно окисляется на воздухе и горит фиолетовым пламенем, образуя оксид калия.', color: '#fb923c' },
    'Na+O': { result: 'Na₂O', desc: 'Натрий горит в кислороде ярким жёлтым пламенем, образуя оксид натрия.', color: '#fbbf24' },
    'H+Cl': { result: 'HCl', desc: 'Водород реагирует с хлором, образуя хлороводород — бесцветный газ с резким запахом.', color: '#4ade80' },
    'Fe+O': { result: 'Fe₂O₃', desc: 'Железо медленно окисляется кислородом — это процесс ржавчины. При нагревании горит яркими искрами.', color: '#ef4444' },
    'Ca+Cl': { result: 'CaCl₂', desc: 'Кальций реагирует с хлором, образуя хлорид кальция — используется как средство против обледенения.', color: '#4ade80' },
    'K+Cl': { result: 'KCl', desc: 'Калий бурно реагирует с хлором, образуя хлорид калия — удобрение, используемое в сельском хозяйстве.', color: '#fb923c' },
};

let labSelected = [];

function renderLab() {
    labSelected = [];
    document.getElementById('lab-result').classList.remove('show');
    document.querySelectorAll('.lab-element').forEach(el => el.classList.remove('selected'));
    document.getElementById('lab-mix-btn').classList.add('disabled');
    renderBeakers();
}

function renderBeakers() {
    const zone = document.getElementById('lab-beakers');
    if (labSelected.length === 0) {
        zone.innerHTML = '<p style="color:var(--text-muted); font-size:0.8rem;">Выбери два элемента выше</p>';
    } else if (labSelected.length === 1) {
        zone.innerHTML = `
            <div style="text-align:center;">
                <div class="lab-beaker">
                    <div class="lab-beaker-liquid" style="background: ${ELEMENT_COLORS[labSelected[0]]}40;"></div>
                </div>
                <div class="lab-beaker-label" style="color:${ELEMENT_COLORS[labSelected[0]]}">${labSelected[0]}</div>
            </div>
            <div class="lab-plus">+</div>
            <div style="text-align:center;">
                <div class="lab-beaker" style="opacity:0.3;">
                    <div class="lab-beaker-liquid" style="background: var(--bg-input); height: 0%;"></div>
                </div>
                <div class="lab-beaker-label">?</div>
            </div>
        `;
    } else {
        zone.innerHTML = `
            <div style="text-align:center;">
                <div class="lab-beaker">
                    <div class="lab-beaker-liquid" style="background: ${ELEMENT_COLORS[labSelected[0]]}40;"></div>
                </div>
                <div class="lab-beaker-label" style="color:${ELEMENT_COLORS[labSelected[0]]}">${labSelected[0]}</div>
            </div>
            <div class="lab-plus">+</div>
            <div style="text-align:center;">
                <div class="lab-beaker">
                    <div class="lab-beaker-liquid" style="background: ${ELEMENT_COLORS[labSelected[1]]}40;"></div>
                </div>
                <div class="lab-beaker-label" style="color:${ELEMENT_COLORS[labSelected[1]]}">${labSelected[1]}</div>
            </div>
        `;
    }
}

function selectElement(el, symbol) {
    // Если уже выбрано 2 — сброс
    if (labSelected.length >= 2) {
        labSelected = [];
        document.querySelectorAll('.lab-element').forEach(e => e.classList.remove('selected'));
        document.getElementById('lab-result').classList.remove('show');
        document.getElementById('lab-mix-btn').classList.add('disabled');
    }

    // Не дублировать
    if (labSelected.includes(symbol)) return;

    el.classList.add('selected');
    labSelected.push(symbol);

    // Кнопка смешать
    if (labSelected.length === 2) {
        document.getElementById('lab-mix-btn').classList.remove('disabled');
    }

    renderBeakers();
}

function mixElements() {
    if (labSelected.length !== 2) return;

    const key1 = labSelected[0] + '+' + labSelected[1];
    const key2 = labSelected[1] + '+' + labSelected[0];
    const reaction = LAB_REACTIONS[key1] || LAB_REACTIONS[key2];

    // Create flash effect
    const zone = document.getElementById('lab-reaction-zone');
    const flash = document.createElement('div');
    flash.className = 'lab-flash';
    flash.style.background = `radial-gradient(circle, ${reaction ? reaction.color : '#888'}60, transparent)`;
    zone.appendChild(flash);
    setTimeout(() => flash.remove(), 600);

    // Create bubbles
    createBubbles(zone, reaction ? reaction.color : '#888');

    // Haptic
    if (tg?.HapticFeedback) {
        tg.HapticFeedback.impactOccurred('heavy');
    }

    // Show result
    const resultDiv = document.getElementById('lab-result');
    setTimeout(() => {
        if (reaction) {
            resultDiv.innerHTML = `
                <div style="font-size:2.5rem; margin-bottom:10px;">⚗️</div>
                <h3 style="color:${reaction.color}; margin-bottom:8px; font-size: 1.1rem;">
                    ${labSelected[0]} + ${labSelected[1]} → ${reaction.result}
                </h3>
                <p style="color:var(--text-secondary); font-size:0.85rem; line-height:1.6;">${reaction.desc}</p>
            `;
        } else {
            resultDiv.innerHTML = `
                <div style="font-size:2.5rem; margin-bottom:10px;">🤔</div>
                <h3 style="margin-bottom:8px;">Нет известной реакции</h3>
                <p style="color:var(--text-secondary); font-size:0.85rem;">Эти элементы не реагируют друг с другом в стандартных условиях. Попробуй другую пару!</p>
            `;
        }
        resultDiv.classList.add('show');
    }, 400);
}

function createBubbles(container, color) {
    for (let i = 0; i < 12; i++) {
        const bubble = document.createElement('div');
        bubble.className = 'lab-bubble';
        const size = 4 + Math.random() * 10;
        bubble.style.cssText = `
            width: ${size}px;
            height: ${size}px;
            background: ${color};
            left: ${30 + Math.random() * 40}%;
            bottom: ${20 + Math.random() * 30}%;
            animation-delay: ${Math.random() * 0.5}s;
            animation-duration: ${0.6 + Math.random() * 0.6}s;
        `;
        container.appendChild(bubble);
        setTimeout(() => bubble.remove(), 1500);
    }
}

// ==========================================
// Утилиты
// ==========================================
function showToast(message) {
    let toast = document.querySelector('.toast');
    if (!toast) {
        toast = document.createElement('div');
        toast.className = 'toast';
        document.body.appendChild(toast);
    }
    toast.textContent = message;
    toast.classList.add('show');
    setTimeout(() => toast.classList.remove('show'), 2500);
}
