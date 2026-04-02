/**
 * API Client for IdeaNavigator Backend
 */

const API_BASE = '/api';

class ApiClient {
    async request(endpoint, options = {}) {
        const url = `${API_BASE}${endpoint}`;
        const config = {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers,
            },
            ...options,
        };

        const response = await fetch(url, config);

        if (!response.ok) {
            const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
            throw new Error(error.detail || `API Error: ${response.status}`);
        }

        return response.json();
    }

    // Ideas
    async createIdea(rawText) {
        return this.request('/ideas', {
            method: 'POST',
            body: JSON.stringify({ raw_text: rawText }),
        });
    }

    async getIdea(ideaId) {
        return this.request(`/ideas/${ideaId}`);
    }

    async listIdeas() {
        return this.request('/ideas');
    }

    // Validation
    async validateIdea(ideaId) {
        return this.request(`/ideas/${ideaId}/validate`, {
            method: 'POST',
        });
    }

    // Clarification
    async clarifyIdea(ideaId, specification) {
        return this.request(`/ideas/${ideaId}/clarify`, {
            method: 'POST',
            body: JSON.stringify(specification),
        });
    }

    // Decomposition
    async decomposeIdea(ideaId) {
        return this.request(`/ideas/${ideaId}/decompose`, {
            method: 'POST',
        });
    }

    // Progress
    async getIdeaStatus(ideaId) {
        return this.request(`/ideas/${ideaId}/status`);
    }

    async updateTaskProgress(ideaId, taskId, progress, actualHours = null, notes = null) {
        return this.request(`/ideas/${ideaId}/tasks/${taskId}/progress`, {
            method: 'PUT',
            body: JSON.stringify({
                progress,
                actual_hours: actualHours,
                notes,
            }),
        });
    }
}

export const api = new ApiClient();
export default api;
