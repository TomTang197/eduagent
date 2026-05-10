<template>
  <section class="admin-console">
    <div class="console-header">
      <h2>Admin Console</h2>
      <p class="subtitle">System configuration, user management, and security audit logs</p>
    </div>

    <el-tabs v-model="activeTab" class="premium-tabs">
      <!-- User Management Tab -->
      <el-tab-pane label="User Management" name="users">
        <div class="tab-toolbar">
          <el-input v-model="searchQuery" placeholder="Search user ID or name..." style="width: 300px">
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button type="primary" :icon="Plus">Create User</el-button>
        </div>
        <el-table :data="users" style="width: 100%">
          <el-table-column prop="userId" label="User ID" width="180" />
          <el-table-column prop="name" label="Full Name" width="220" />
          <el-table-column prop="role" label="Role" width="150">
            <template #default="scope">
              <el-tag :type="roleTagType(scope.row.role)" effect="dark">
                {{ scope.row.role.toUpperCase() }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column prop="status" label="Status" width="120">
            <template #default="scope">
              <el-switch
                v-model="scope.row.active"
                inline-prompt
                active-text="Active"
                inactive-text="Suspended"
                style="--el-switch-on-color: #13ce66; --el-switch-off-color: #ff4949"
              />
            </template>
          </el-table-column>
          <el-table-column label="Actions" align="right">
            <template #default>
              <el-button link type="primary" size="small">Edit</el-button>
              <el-button link type="danger" size="small">Reset Password</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- Audit Logs Tab -->
      <el-tab-pane label="Audit Logs" name="audit">
        <el-alert
          title="Security and compliance events. Logs are immutable and retained for 90 days."
          type="info"
          show-icon
          style="margin-bottom: 20px"
          :closable="false"
        />
        <el-table :data="auditLogs" style="width: 100%" stripe>
          <el-table-column prop="timestamp" label="Timestamp" width="180" />
          <el-table-column prop="actor" label="Actor (User ID)" width="150" />
          <el-table-column prop="action" label="Action" width="180">
            <template #default="scope">
              <code>{{ scope.row.action }}</code>
            </template>
          </el-table-column>
          <el-table-column prop="resource" label="Resource Target" />
          <el-table-column prop="status" label="Result" width="100">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'SUCCESS' ? 'success' : 'danger'" size="small">
                {{ scope.row.status }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
        <div class="pagination-wrap">
          <el-pagination background layout="prev, pager, next" :total="50" />
        </div>
      </el-tab-pane>

      <!-- System Settings Tab -->
      <el-tab-pane label="System Configuration" name="settings">
        <el-card shadow="never" class="settings-card">
          <el-form label-position="left" label-width="250px" style="max-width: 600px">
            <el-divider content-position="left">Authentication</el-divider>
            <el-form-item label="JWT Expiration (Minutes)">
              <el-input-number v-model="settings.jwtTtl" :min="15" :max="1440" />
            </el-form-item>
            <el-form-item label="Allow Open Registration">
              <el-switch v-model="settings.openRegistration" />
            </el-form-item>

            <el-divider content-position="left">Infrastructure Connections</el-divider>
            <el-form-item label="Milvus Endpoint">
              <el-input v-model="settings.milvusUri" placeholder="grpc://localhost:19530" />
            </el-form-item>
            <el-form-item label="Redis Broker URL">
              <el-input v-model="settings.redisUri" placeholder="redis://localhost:6379/0" />
            </el-form-item>
            <el-form-item label="MinIO Bucket Name">
              <el-input v-model="settings.minioBucket" />
            </el-form-item>
            
            <el-divider content-position="left">AI Models</el-divider>
            <el-form-item label="Primary LLM Provider">
              <el-select v-model="settings.llmProvider">
                <el-option label="OpenAI (gpt-4o)" value="openai" />
                <el-option label="Anthropic (claude-3-5-sonnet)" value="anthropic" />
                <el-option label="Local (llama-3)" value="local" />
              </el-select>
            </el-form-item>
            
            <el-form-item style="margin-top: 30px">
              <el-button type="primary" :loading="saving" @click="saveSettings">
                Save Configuration
              </el-button>
              <el-button @click="resetSettings">Reset</el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { Search, Plus } from '@element-plus/icons-vue';
import { ElMessage } from 'element-plus';

const activeTab = ref('users');
const searchQuery = ref('');
const saving = ref(false);

// Mock Users
const users = ref([
  { userId: 'admin', name: 'System Administrator', role: 'admin', active: true },
  { userId: 'teacher-1', name: 'Dr. Alan Turing', role: 'teacher', active: true },
  { userId: 'stu-842', name: 'Ada Lovelace', role: 'student', active: true },
  { userId: 'stu-911', name: 'John von Neumann', role: 'student', active: false },
]);

function roleTagType(role: string) {
  if (role === 'admin') return 'danger';
  if (role === 'teacher') return 'warning';
  return 'info';
}

// Mock Audit Logs
const auditLogs = ref([
  { timestamp: '2026-05-07 09:30:12', actor: 'admin', action: 'UPDATE_ROLE', resource: 'user:stu-911', status: 'SUCCESS' },
  { timestamp: '2026-05-07 09:15:00', actor: 'teacher-1', action: 'UPSERT_KNOWLEDGE', resource: 'doc:chapter-1', status: 'SUCCESS' },
  { timestamp: '2026-05-07 08:45:22', actor: 'stu-842', action: 'SUBMIT_ASSIGNMENT', resource: 'submission:cs101-hw1', status: 'SUCCESS' },
  { timestamp: '2026-05-07 01:20:05', actor: 'unknown', action: 'LOGIN_ATTEMPT', resource: 'system:auth', status: 'FAILED' },
]);

// Mock Settings
const settings = ref({
  jwtTtl: 1440,
  openRegistration: false,
  milvusUri: 'grpc://milvus:19530',
  redisUri: 'redis://redis:6379/0',
  minioBucket: 'eduagent-storage',
  llmProvider: 'openai'
});

async function saveSettings() {
  saving.value = true;
  setTimeout(() => {
    saving.value = false;
    ElMessage.success('System configuration saved and applied.');
  }, 1000);
}

function resetSettings() {
  ElMessage.info('Settings reset to last saved state.');
}
</script>

<style scoped>
.admin-console {
  max-width: 1200px;
  margin: 0 auto;
}
.console-header {
  margin-bottom: 24px;
}
.console-header h2 {
  font-size: 28px;
  margin: 0 0 8px 0;
  color: var(--el-text-color-primary);
}
.subtitle {
  color: var(--el-text-color-secondary);
  margin: 0;
}
.premium-tabs {
  background: white;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.05);
  padding: 20px;
}
.tab-toolbar {
  display: flex;
  justify-content: space-between;
  margin-bottom: 16px;
}
.settings-card {
  border-radius: 8px;
}
.pagination-wrap {
  display: flex;
  justify-content: center;
  margin-top: 20px;
}
code {
  background-color: var(--el-fill-color-light);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 12px;
}
</style>
