/**
 * API модуль — запросы к бэкенду.
 * Все fetch-запросы к серверу идут через этот файл.
 */

// URL бэкенда (меняется при деплое)
const API_BASE = localStorage.getItem('api_url') || 'https://potentiometric-memorisingly-chace.ngrok-free.dev';

const api = {
    async request(method, path, body = null) {
        const opts = {
            method,
            headers: {
                'Content-Type': 'application/json',
                'ngrok-skip-browser-warning': 'true' // Bypass ngrok HTML warning
            },
        };
        if (body) opts.body = JSON.stringify(body);

        try {
            const res = await fetch(`${API_BASE}${path}`, opts);
            const data = await res.json();
            if (!res.ok) throw new Error(data.detail || 'API error');
            return data;
        } catch (err) {
            console.error(`API ${method} ${path}:`, err);
            throw err;
        }
    },

    // Пользователи
    register(telegramId, username, fullName, className) {
        return this.request('POST', '/api/register', {
            telegram_id: telegramId,
            username,
            full_name: fullName,
            class_name: className,
        });
    },

    getUser(telegramId) {
        return this.request('GET', `/api/user/${telegramId}`);
    },

    updateUser(telegramId, updates) {
        return this.request('PUT', `/api/user/${telegramId}`, updates);
    },

    // Предметы и уроки
    getSubjects() {
        return this.request('GET', '/api/subjects');
    },

    getLessons(subjectId) {
        return this.request('GET', `/api/lessons/${subjectId}`);
    },

    getLesson(lessonId) {
        return this.request('GET', `/api/lesson/${lessonId}`);
    },

    // Квиз
    submitQuiz(telegramId, lessonId, score, maxScore) {
        return this.request('POST', '/api/quiz/submit', {
            telegram_id: telegramId,
            lesson_id: lessonId,
            score,
            max_score: maxScore,
        });
    },

    // Аналитика
    getAnalytics(telegramId) {
        return this.request('GET', `/api/analytics/${telegramId}`);
    },

    // Лаборатория
    getLabReaction(element1, element2) {
        return this.request('GET', `/api/lab/reaction?element1=${element1}&element2=${element2}`);
    },
};
