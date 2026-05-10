<template>
  <section class="teacher-console">
    <div class="console-header">
      <h2>Teacher Console</h2>
      <p class="subtitle">Manage course materials, review gradings, and resolve AI knowledge gaps</p>
    </div>

    <el-row :gutter="20" class="stat-cards">
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-blue">
          <div class="stat-content">
            <div class="stat-title">Knowledge Docs</div>
            <div class="stat-value">24</div>
          </div>
          <el-icon class="stat-icon"><Document /></el-icon>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-orange">
          <div class="stat-content">
            <div class="stat-title">Pending Gradings</div>
            <div class="stat-value">12</div>
          </div>
          <el-icon class="stat-icon"><EditPen /></el-icon>
        </el-card>
      </el-col>
      <el-col :span="8">
        <el-card shadow="hover" class="stat-card stat-red">
          <div class="stat-content">
            <div class="stat-title">Knowledge Gaps</div>
            <div class="stat-value">3</div>
          </div>
          <el-icon class="stat-icon"><Warning /></el-icon>
        </el-card>
      </el-col>
    </el-row>

    <el-tabs v-model="activeTab" class="premium-tabs">
      <!-- Knowledge Management Tab -->
      <el-tab-pane label="Knowledge Base" name="knowledge">
        <div class="tab-toolbar">
          <el-input v-model="searchQuery" placeholder="Search documents..." style="width: 300px">
            <template #prefix>
              <el-icon><Search /></el-icon>
            </template>
          </el-input>
          <el-button type="primary" :icon="Upload">Upload Document</el-button>
        </div>
        <el-table :data="documents" style="width: 100%" v-loading="loading.docs">
          <el-table-column prop="title" label="Document Title" />
          <el-table-column prop="course" label="Course" width="180" />
          <el-table-column prop="date" label="Uploaded At" width="180" />
          <el-table-column prop="status" label="Status" width="120">
            <template #default="scope">
              <el-tag :type="scope.row.status === 'Indexed' ? 'success' : 'warning'">
                {{ scope.row.status }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Actions" width="120" align="right">
            <template #default>
              <el-button link type="primary" size="small">Edit</el-button>
              <el-button link type="danger" size="small">Delete</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- Grading Queue Tab -->
      <el-tab-pane label="Grading Queue" name="grading">
        <el-alert
          title="These submissions require manual review due to subjective answers or failed edge cases."
          type="info"
          show-icon
          style="margin-bottom: 20px"
          :closable="false"
        />
        <el-table :data="gradings" style="width: 100%">
          <el-table-column prop="student" label="Student ID" width="150" />
          <el-table-column prop="course" label="Course" width="180" />
          <el-table-column prop="score" label="AI Score" width="120">
            <template #default="scope">
              <span class="score-badge">{{ scope.row.score }} / 100</span>
            </template>
          </el-table-column>
          <el-table-column prop="weak_points" label="Flagged Issues">
            <template #default="scope">
              <el-tag size="small" type="danger" v-for="point in scope.row.weak_points" :key="point" style="margin-right: 4px">
                {{ point }}
              </el-tag>
            </template>
          </el-table-column>
          <el-table-column label="Actions" width="120" align="right">
            <template #default>
              <el-button size="small" type="primary">Review</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>

      <!-- Knowledge Gaps Tab -->
      <el-tab-pane label="Knowledge Gaps" name="gaps">
        <el-alert
          title="Questions asked by students where the AI had low confidence (< 60%). Please review and add to knowledge base."
          type="warning"
          show-icon
          style="margin-bottom: 20px"
          :closable="false"
        />
        <el-table :data="gaps" style="width: 100%">
          <el-table-column prop="question" label="Student Question" />
          <el-table-column prop="confidence" label="Confidence" width="120">
            <template #default="scope">
              <span style="color: var(--el-color-danger); font-weight: bold">{{ (scope.row.confidence * 100).toFixed(0) }}%</span>
            </template>
          </el-table-column>
          <el-table-column prop="date" label="Date Asked" width="180" />
          <el-table-column label="Actions" width="180" align="right">
            <template #default>
              <el-button size="small" type="success" plain>Provide Answer</el-button>
            </template>
          </el-table-column>
        </el-table>
      </el-tab-pane>
    </el-tabs>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { Document, EditPen, Warning, Search, Upload } from '@element-plus/icons-vue';

const activeTab = ref('knowledge');
const searchQuery = ref('');
const loading = ref({
  docs: false
});

// Mock Data
const documents = ref([
  { id: '1', title: 'Chapter 1: Intro to Python', course: 'CS101', date: '2026-05-01', status: 'Indexed' },
  { id: '2', title: 'Syllabus Fall 2026', course: 'CS101', date: '2026-05-02', status: 'Indexed' },
  { id: '3', title: 'Midterm Practice Set', course: 'CS201', date: '2026-05-05', status: 'Processing' },
]);

const gradings = ref([
  { id: '101', student: 'stu-842', course: 'CS101', score: 85, weak_points: ['q3_essay', 'q5_code_edge_case'] },
  { id: '102', student: 'stu-911', course: 'CS201', score: 60, weak_points: ['q1_subjective'] },
]);

const gaps = ref([
  { id: 'g1', question: 'Will the midterm cover chapter 4 and the appendix?', confidence: 0.35, date: '2026-05-06' },
  { id: 'g2', question: 'How exactly does the grading script evaluate infinite loops?', confidence: 0.42, date: '2026-05-06' },
  { id: 'g3', question: 'Can I get an extension for Assignment 3 due to illness?', confidence: 0.15, date: '2026-05-05' },
]);
</script>

<style scoped>
.teacher-console {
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
.stat-cards {
  margin-bottom: 24px;
}
.stat-card {
  border: none;
  border-radius: 8px;
  position: relative;
  overflow: hidden;
}
.stat-content {
  position: relative;
  z-index: 2;
}
.stat-title {
  font-size: 14px;
  color: var(--el-text-color-secondary);
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.stat-value {
  font-size: 32px;
  font-weight: bold;
  color: var(--el-text-color-primary);
}
.stat-icon {
  position: absolute;
  right: -10px;
  bottom: -10px;
  font-size: 80px;
  opacity: 0.1;
  z-index: 1;
}
.stat-blue .stat-icon { color: var(--el-color-primary); }
.stat-orange .stat-icon { color: var(--el-color-warning); }
.stat-red .stat-icon { color: var(--el-color-danger); }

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
.score-badge {
  font-family: monospace;
  background: var(--el-fill-color-light);
  padding: 4px 8px;
  border-radius: 4px;
  font-weight: bold;
}
</style>
