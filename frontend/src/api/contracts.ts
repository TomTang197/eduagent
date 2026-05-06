export const apiRoutes = {
  health: { method: 'GET', path: '/health' },
  login: { method: 'POST', path: '/auth/login' },
  answerQuestion: { method: 'POST', path: '/qa/answer' },
  gradeSubmission: { method: 'POST', path: '/grading/submissions' },
  reviewResume: { method: 'POST', path: '/resumes/reviews' },
  startInterview: { method: 'POST', path: '/interviews' },
  runPipeline: { method: 'POST', path: '/pipelines/run' },
} as const;

export type ApiRouteName = keyof typeof apiRoutes;
