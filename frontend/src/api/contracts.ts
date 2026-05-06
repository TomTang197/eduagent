export const apiRoutes = {
  health: { method: 'GET', path: '/health' },
  login: { method: 'POST', path: '/auth/login' },
  registerKnowledgeDocument: { method: 'POST', path: '/knowledge/documents' },
  answerQuestion: { method: 'POST', path: '/qa/answer' },
  gradeSubmission: { method: 'POST', path: '/grading/submissions' },
  reviewResume: { method: 'POST', path: '/resumes/reviews' },
  startInterview: { method: 'POST', path: '/interviews' },
  runPipeline: { method: 'POST', path: '/pipelines/run' },
  submitJob: { method: 'POST', path: '/jobs' },
  jobStatus: { method: 'GET', path: '/jobs/{job_id}' },
} as const;

export type ApiRouteName = keyof typeof apiRoutes;
