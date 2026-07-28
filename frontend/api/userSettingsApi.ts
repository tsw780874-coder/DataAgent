import { AuthUser } from '../auth/authTypes';
import { apiRequest } from './apiClient';

export type LanguageCode = 'zh-CN' | 'en-US';
export type ThemeCode = 'light' | 'dark';
export type ModelId = 'deepseek-v4-pro' | 'deepseek-v4-flash' | 'qwen3.6-flash' | 'glm-4.7-flash' | 'groq';

export interface UserPreferences {
  language: LanguageCode;
  theme: ThemeCode;
  default_model: ModelId | null;
}

export interface ProfileUpdatePayload {
  displayName: string;
  email: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
  confirm_password: string;
}

export const userSettingsApi = {
  getPreferences(): Promise<UserPreferences> {
    return apiRequest<UserPreferences>('/users/me/preferences');
  },

  savePreferences(payload: UserPreferences): Promise<UserPreferences> {
    return apiRequest<UserPreferences>('/users/me/preferences', {
      method: 'PUT',
      body: JSON.stringify(payload),
    });
  },

  updateProfile(payload: ProfileUpdatePayload): Promise<AuthUser> {
    return apiRequest<AuthUser>('/users/me/profile', {
      method: 'PATCH',
      body: JSON.stringify(payload),
    });
  },

  changePassword(payload: ChangePasswordPayload): Promise<void> {
    return apiRequest<void>('/users/me/change-password', {
      method: 'POST',
      body: JSON.stringify(payload),
    });
  },
};
