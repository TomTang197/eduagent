import { createRouter, createWebHistory } from 'vue-router';
import AdminView from '../views/AdminView.vue';
import StudentView from '../views/StudentView.vue';
import TeacherView from '../views/TeacherView.vue';

export const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', redirect: '/student' },
    { path: '/student', component: StudentView, meta: { role: 'student' } },
    { path: '/teacher', component: TeacherView, meta: { role: 'teacher' } },
    { path: '/admin', component: AdminView, meta: { role: 'admin' } },
  ],
});
