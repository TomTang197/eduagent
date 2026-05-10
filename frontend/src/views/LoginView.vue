<template>
  <div class="login-container">
    <el-card class="login-card">
      <h2>Welcome to EduAgent</h2>
      <el-form :model="loginForm" @submit.prevent="handleLogin" label-width="80px">
        <el-form-item label="User ID">
          <el-input v-model="loginForm.user_id" placeholder="Enter your ID (e.g. admin, student-1)" />
        </el-form-item>
        <el-form-item label="Password">
          <el-input v-model="loginForm.password" type="password" placeholder="Enter your password" show-password />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" native-type="submit" :loading="loading" class="login-button">
            Log In
          </el-button>
        </el-form-item>
      </el-form>
      <el-alert v-if="error" :title="error" type="error" show-icon :closable="false" />
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { useRouter } from 'vue-router';
import { postJson } from '../api/client';
import { useAuthStore } from '../stores/auth';

const router = useRouter();
const authStore = useAuthStore();

const loginForm = ref({
  user_id: '',
  password: '',
});

const loading = ref(false);
const error = ref('');

async function handleLogin() {
  if (!loginForm.value.user_id || !loginForm.value.password) {
    error.value = 'Please enter user ID and password';
    return;
  }
  
  loading.value = true;
  error.value = '';
  
  try {
    const res = await postJson<{ access_token: string, token_type: string }>('/auth/login', {
      user_id: loginForm.value.user_id,
      password: loginForm.value.password,
    });
    
    authStore.setToken(res.data.access_token);
    
    // Redirect based on role
    if (authStore.role === 'admin') {
      router.push('/admin');
    } else if (authStore.role === 'teacher') {
      router.push('/teacher');
    } else {
      router.push('/student');
    }
  } catch (err: any) {
    error.value = err.message || 'Login failed. Please check your credentials.';
  } finally {
    loading.value = false;
  }
}
</script>

<style scoped>
.login-container {
  display: flex;
  justify-content: center;
  align-items: center;
  height: 100vh;
  background-color: #f5f7fa;
}
.login-card {
  width: 400px;
}
.login-card h2 {
  text-align: center;
  margin-bottom: 20px;
}
.login-button {
  width: 100%;
}
</style>
