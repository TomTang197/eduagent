<template>
  <section class="student-workspace">
    <div class="workspace-header">
      <h2>Student Workspace</h2>
      <p class="subtitle">Your personalized learning and assessment hub</p>
    </div>

    <el-tabs v-model="activeTab" class="premium-tabs">
      <!-- Q&A Tab -->
      <el-tab-pane label="Course Q&A" name="qa">
        <el-card shadow="hover" class="chat-card">
          <div class="chat-history">
            <div 
              v-for="(msg, index) in chatHistory" 
              :key="index" 
              :class="['chat-message', msg.role === 'student' ? 'message-student' : 'message-agent']"
            >
              <div class="message-bubble">{{ msg.content }}</div>
              <div class="message-meta" v-if="msg.role === 'agent' && msg.confidence">
                Confidence: {{ (msg.confidence * 100).toFixed(0) }}%
              </div>
            </div>
            <div v-if="loading.qa" class="chat-message message-agent">
              <div class="message-bubble typing-indicator">Agent is thinking...</div>
            </div>
          </div>
          <div class="chat-input-area">
            <el-input
              v-model="questionInput"
              placeholder="Ask anything about the course..."
              @keyup.enter="askQuestion"
            >
              <template #append>
                <el-button type="primary" :loading="loading.qa" @click="askQuestion">
                  Send
                </el-button>
              </template>
            </el-input>
          </div>
        </el-card>
      </el-tab-pane>

      <!-- Assignment Tab -->
      <el-tab-pane label="Assignments" name="assignment">
        <el-card shadow="hover" class="action-card">
          <template #header>
            <div class="card-header">
              <span>Submit Assignment</span>
            </div>
          </template>
          <el-form label-position="top">
            <el-form-item label="Select Course">
              <el-select v-model="assignmentForm.courseId" placeholder="Select a course" style="width: 100%">
                <el-option label="Introduction to Computer Science" value="cs101" />
                <el-option label="Data Structures and Algorithms" value="cs201" />
              </el-select>
            </el-form-item>
            <el-form-item label="Code / Answer Submission">
              <el-input
                v-model="assignmentForm.code"
                type="textarea"
                :rows="8"
                placeholder="Paste your code or essay here..."
                style="font-family: monospace"
              />
            </el-form-item>
            <el-button type="primary" @click="submitAssignment" :loading="loading.assignment">
              Submit for Grading
            </el-button>
          </el-form>
        </el-card>
      </el-tab-pane>

      <!-- Career Prep Tab -->
      <el-tab-pane label="Career Prep" name="career">
        <el-card shadow="hover" class="action-card">
          <template #header>
            <div class="card-header">
              <span>Resume Review & Mock Interview</span>
            </div>
          </template>
          <el-alert
            title="Upload your latest resume to receive AI-driven feedback and generate a personalized mock interview."
            type="info"
            show-icon
            style="margin-bottom: 20px"
            :closable="false"
          />
          <el-upload
            class="upload-demo"
            drag
            action="https://run.mocky.io/v3/9d059bf9-4660-45f2-925d-ce80ad6c4d15"
            multiple
          >
            <el-icon class="el-icon--upload"><upload-filled /></el-icon>
            <div class="el-upload__text">
              Drop file here or <em>click to upload</em>
            </div>
            <template #tip>
              <div class="el-upload__tip">
                PDF or DOCX files with a size less than 2MB
              </div>
            </template>
          </el-upload>
          <div style="margin-top: 20px; text-align: right">
             <el-button type="success" plain disabled>Start Mock Interview</el-button>
          </div>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </section>
</template>

<script setup lang="ts">
import { ref } from 'vue';
import { postJson } from '../api/client';
import { ElMessage } from 'element-plus';
import { UploadFilled } from '@element-plus/icons-vue';

const activeTab = ref('qa');

// Q&A State
const questionInput = ref('');
const chatHistory = ref<{role: string, content: string, confidence?: number}[]>([
  { role: 'agent', content: 'Hello! I am your AI teaching assistant. How can I help you today?' }
]);
const loading = ref({
  qa: false,
  assignment: false
});

// Assignment State
const assignmentForm = ref({
  courseId: '',
  code: ''
});

async function askQuestion() {
  if (!questionInput.value.trim()) return;
  
  const q = questionInput.value;
  chatHistory.value.push({ role: 'student', content: q });
  questionInput.value = '';
  loading.value.qa = true;
  
  try {
    const res = await postJson<any>('/pipelines/run', {
      intent: 'question',
      payload: { question: q, course_id: 'default' }
    });
    
    // Extract answer from the pipeline result
    const step = res.data.steps.find((s: any) => s.name === 'question_answering');
    chatHistory.value.push({ 
      role: 'agent', 
      content: step ? 'Your answer has been processed (pipeline simulation).' : 'Sorry, could not process that.',
      confidence: step ? step.output.confidence : 0
    });
  } catch (e: any) {
    ElMessage.error(e.message || 'Failed to get answer');
    chatHistory.value.push({ role: 'agent', content: 'An error occurred while connecting to the server.' });
  } finally {
    loading.value.qa = false;
  }
}

async function submitAssignment() {
  if (!assignmentForm.value.code) {
    ElMessage.warning('Please enter some code or text before submitting.');
    return;
  }
  loading.value.assignment = true;
  setTimeout(() => {
    loading.value.assignment = false;
    ElMessage.success('Assignment submitted successfully! Pending grading.');
    assignmentForm.value.code = '';
  }, 1500);
}
</script>

<style scoped>
.student-workspace {
  max-width: 1000px;
  margin: 0 auto;
}
.workspace-header {
  margin-bottom: 30px;
}
.workspace-header h2 {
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
.action-card {
  border: none;
  border-radius: 8px;
}
.chat-card {
  height: 600px;
  display: flex;
  flex-direction: column;
  border: none;
}
:deep(.el-card__body) {
  display: flex;
  flex-direction: column;
  height: 100%;
  padding: 0;
}
.chat-history {
  flex: 1;
  overflow-y: auto;
  padding: 20px;
  background-color: var(--el-fill-color-extra-light);
}
.chat-input-area {
  padding: 20px;
  border-top: 1px solid var(--el-border-color-light);
  background: white;
}
.chat-message {
  margin-bottom: 20px;
  display: flex;
  flex-direction: column;
}
.message-student {
  align-items: flex-end;
}
.message-agent {
  align-items: flex-start;
}
.message-bubble {
  max-width: 70%;
  padding: 12px 16px;
  border-radius: 12px;
  line-height: 1.5;
}
.message-student .message-bubble {
  background-color: var(--el-color-primary);
  color: white;
  border-bottom-right-radius: 4px;
}
.message-agent .message-bubble {
  background-color: white;
  color: var(--el-text-color-primary);
  border: 1px solid var(--el-border-color-light);
  border-bottom-left-radius: 4px;
  box-shadow: 0 2px 8px rgba(0,0,0,0.04);
}
.message-meta {
  font-size: 12px;
  color: var(--el-text-color-secondary);
  margin-top: 4px;
  margin-left: 4px;
}
.typing-indicator {
  font-style: italic;
  color: var(--el-text-color-secondary);
}
</style>
