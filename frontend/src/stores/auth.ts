import { defineStore } from 'pinia';

export type UserRole = 'student' | 'teacher' | 'admin';

export const useAuthStore = defineStore('auth', {
  state: () => ({
    userId: 'local-user',
    role: 'student' as UserRole,
  }),
  actions: {
    switchRole(role: UserRole) {
      this.role = role;
    },
  },
});
