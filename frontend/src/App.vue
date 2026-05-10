<template>
  <el-container class="app-shell" v-if="authStore.isAuthenticated">
    <el-aside width="240px" class="sidebar">
      <div class="sidebar-header">
        <h1>EduAgent</h1>
        <p class="user-badge">{{ authStore.role.toUpperCase() }}</p>
      </div>
      <el-menu router :default-active="$route.path">
        <el-menu-item index="/student" v-if="authStore.role === 'student' || authStore.role === 'admin'">
          Student Workspace
        </el-menu-item>
        <el-menu-item index="/teacher" v-if="authStore.role === 'teacher' || authStore.role === 'admin'">
          Teacher Console
        </el-menu-item>
        <el-menu-item index="/admin" v-if="authStore.role === 'admin'">
          Admin Console
        </el-menu-item>
      </el-menu>
      <div class="sidebar-footer">
        <el-button type="danger" text @click="logout" style="width: 100%">Logout</el-button>
      </div>
    </el-aside>
    <el-main>
      <router-view />
    </el-main>
  </el-container>
  <router-view v-else />
</template>

<script setup lang="ts">
import { useRouter } from 'vue-router';
import { useAuthStore } from './stores/auth';

const authStore = useAuthStore();
const router = useRouter();

function logout() {
  authStore.clearToken();
  router.push('/login');
}
</script>

<style scoped>
.app-shell {
  min-height: 100vh;
}
.sidebar {
  display: flex;
  flex-direction: column;
  border-right: solid 1px var(--el-menu-border-color);
}
.sidebar-header {
  padding: 20px;
  text-align: center;
}
.sidebar-header h1 {
  margin: 0 0 10px 0;
  font-size: 24px;
}
.user-badge {
  margin: 0;
  font-size: 12px;
  color: var(--el-color-info);
  background: var(--el-fill-color-light);
  border-radius: 4px;
  padding: 2px 8px;
  display: inline-block;
}
.sidebar-footer {
  margin-top: auto;
  padding: 20px;
}
</style>
