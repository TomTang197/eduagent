import { defineStore } from 'pinia';
import { computed, ref } from 'vue';

export type UserRole = 'student' | 'teacher' | 'admin' | '';

export const useAuthStore = defineStore('auth', () => {
  const token = ref<string | null>(localStorage.getItem('jwt_token'));
  const userId = ref<string>('');
  const role = ref<UserRole>('');
  const permissions = ref<string[]>([]);

  const isAuthenticated = computed(() => !!token.value);

  function _decodeToken(jwt: string) {
    try {
      const payloadBase64 = jwt.split('.')[1];
      const payload = JSON.parse(atob(payloadBase64));
      userId.value = payload.sub || '';
      role.value = payload.role as UserRole || '';
      permissions.value = payload.permissions || [];
    } catch (e) {
      console.error('Failed to decode JWT:', e);
      clearToken();
    }
  }

  // Initialize state if token is present
  if (token.value) {
    _decodeToken(token.value);
  }

  function setToken(newToken: string) {
    token.value = newToken;
    localStorage.setItem('jwt_token', newToken);
    _decodeToken(newToken);
  }

  function clearToken() {
    token.value = null;
    userId.value = '';
    role.value = '';
    permissions.value = [];
    localStorage.removeItem('jwt_token');
  }

  function hasPermission(perm: string): boolean {
    return permissions.value.includes(perm);
  }

  return {
    token,
    userId,
    role,
    permissions,
    isAuthenticated,
    setToken,
    clearToken,
    hasPermission,
  };
});
