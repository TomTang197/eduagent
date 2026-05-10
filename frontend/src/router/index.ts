import { createRouter, createWebHistory } from 'vue-router';
import AdminView from '../views/AdminView.vue';
import LoginView from '../views/LoginView.vue';
import StudentView from '../views/StudentView.vue';
import TeacherView from '../views/TeacherView.vue';
import { useAuthStore } from '../stores/auth';

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/student' },
    { path: '/login', component: LoginView, meta: { public: true } },
    { path: '/student', component: StudentView, meta: { role: 'student' } },
    { path: '/teacher', component: TeacherView, meta: { role: 'teacher' } },
    { path: '/admin', component: AdminView, meta: { role: 'admin' } },
  ],
});

router.beforeEach((to, from, next) => {
  const authStore = useAuthStore();
  const isPublic = to.meta.public;

  if (!isPublic && !authStore.isAuthenticated) {
    return next('/login');
  }

  if (to.meta.role && authStore.role !== to.meta.role && authStore.role !== 'admin') {
    // Basic redirect if not matching role and not admin (admin sees all)
    // Could alternatively redirect to a 403 page or their default dashboard
    if (authStore.role === 'teacher') return next('/teacher');
    if (authStore.role === 'student') return next('/student');
    return next('/');
  }

  next();
});
