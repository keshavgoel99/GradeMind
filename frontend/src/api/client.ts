export interface Exam {
  id: number;
  exam_name: string;
  subject: string;
  class_name: string;
  assessment_mode: 'Individual' | 'Collaborative';
  total_marks: number;
  created_at: string;
}

export interface Question {
  id: number;
  question_number: number;
  question_text: string;
  max_marks: number;
}

export interface Criterion {
  id: number;
  criterion_name: string;
  description: string;
  max_marks: number;
  keywords: string;
  misconceptions: string;
}

export interface ReferenceAnswer {
  id: number;
  answer_text: string;
}

export interface Submission {
  id: number;
  student_identifier: string;
  answer_text: string;
  status: string;
  submitted_at: string;
}

export interface AssessmentCriterionResult {
  criterion_id?: number | null;
  criterion: string;
  max_marks: number;
  similarity: number;
  keyword_coverage: number | null;
  matched_keywords: string[];
  partially_matched_keywords: string[];
  missing_keywords: string[];
  concept_coverage: number | null;
  reference_coverage: number | null;
  reference_consensus_coverage: number | null;
  reference_unique_coverage: number | null;
  detected_misconceptions: string[];
  detected_contradictions?: { sentence: string; confidence: number }[];
  suggested_marks: number;
  evidence: string;
  review_required: boolean;
}

export interface AssessmentSummary {
  run_id: number;
  student_identifier: string;
  question_id: number;
  total_suggested_marks: number;
  status: string;
  final_marks: number | null;
  assessed_at: string;
}

export interface DashboardData {
  total_exams: number;
  total_assessments: number;
  pending_reviews: number;
  exams: Exam[];
}

export interface RubricReviewData {
  status: {
    status: string;
    approved_count: number;
    required_approvals: number;
    change_requests: number;
    rubric_version: number;
  };
  questions: (Question & { criteria: Criterion[] })[];
  reviews: {
    teacher_name: string;
    decision: string;
    comments: string;
    change_category: string;
    reviewed_at: string;
    reviewed_version: number;
  }[];
  open_requests: {
    id: number;
    teacher_name: string;
    rubric_version: number;
    category: string;
    comments: string;
    status: string;
    resolution_notes: string;
    created_at: string;
  }[];
  addressed_requests: {
    id: number;
    teacher_name: string;
    rubric_version: number;
    category: string;
    comments: string;
    status: string;
    resolution_notes: string;
    created_at: string;
  }[];
}

export interface AnalyticsData {
  summary: {
    total_exams: number;
    total_submissions: number;
    total_assessments: number;
    approved_assessments: number;
    pending_reviews: number;
    avg_score_pct: number;
    avg_ai_teacher_delta: number;
  };
  exam_summary: {
    exam_name: string;
    subject: string;
    submissions: number;
    approved: number;
    pending: number;
    avg_final_marks: number;
    avg_ai_marks: number;
  }[];
  approved_scores: {
    exam_name: string;
    student_identifier: string;
    score_pct: number;
    ai_teacher_delta: number;
  }[];
  criterion_stats: {
    criterion_name: string;
    evaluations: number;
    avg_similarity_pct: number;
    review_flag_pct: number;
    avg_score_pct: number;
  }[];
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  getDashboard: () => request<DashboardData>('/api/dashboard'),
  listExams: () => request<Exam[]>('/api/exams'),
  createExam: (payload: {
    exam_name: string;
    subject: string;
    class_name: string;
    assessment_mode: string;
    total_marks: number;
    required_approvals: number;
  }) => request<{ id: number }>('/api/exams', { method: 'POST', body: JSON.stringify(payload) }),

  listQuestions: (examId: number) => request<Question[]>(`/api/exams/${examId}/questions`),
  createQuestion: (examId: number, payload: { question_number: number; question_text: string; max_marks: number }) =>
    request<{ id: number }>(`/api/exams/${examId}/questions`, { method: 'POST', body: JSON.stringify(payload) }),
  updateQuestion: (questionId: number, payload: { question_number: number; question_text: string; max_marks: number }) =>
    request<{ updated: boolean }>(`/api/questions/${questionId}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listCriteria: (questionId: number) => request<Criterion[]>(`/api/questions/${questionId}/criteria`),
  createCriterion: (
    questionId: number,
    payload: { criterion_name: string; description: string; max_marks: number; keywords: string; misconceptions: string },
  ) => request<{ created: boolean }>(`/api/questions/${questionId}/criteria`, { method: 'POST', body: JSON.stringify(payload) }),
  updateCriterion: (
    criterionId: number,
    payload: { criterion_name: string; description: string; max_marks: number; keywords: string; misconceptions: string },
  ) => request<{ updated: boolean }>(`/api/criteria/${criterionId}`, { method: 'PUT', body: JSON.stringify(payload) }),

  listReferences: (questionId: number) => request<ReferenceAnswer[]>(`/api/questions/${questionId}/references`),
  createReference: (questionId: number, answer_text: string) =>
    request<{ created: boolean }>(`/api/questions/${questionId}/references`, {
      method: 'POST',
      body: JSON.stringify({ answer_text }),
    }),
  updateReference: (referenceId: number, answer_text: string) =>
    request<{ updated: boolean }>(`/api/references/${referenceId}`, {
      method: 'PUT',
      body: JSON.stringify({ answer_text }),
    }),

  getRubricReview: (examId: number) => request<RubricReviewData>(`/api/exams/${examId}/rubric-review`),
  submitRubricReview: (
    examId: number,
    payload: { teacher_name: string; decision: string; comments: string; change_category: string },
  ) => request<{ submitted: boolean }>(`/api/exams/${examId}/rubric-review`, { method: 'POST', body: JSON.stringify(payload) }),
  resolveChangeRequest: (requestId: number, resolution_notes: string) =>
    request<{ resolved: boolean }>(`/api/change-requests/${requestId}/resolve`, {
      method: 'POST',
      body: JSON.stringify({ resolution_notes }),
    }),

  listSubmissions: (questionId: number) => request<Submission[]>(`/api/questions/${questionId}/submissions`),
  createSubmission: (questionId: number, payload: { student_identifier: string; answer_text: string; allow_resubmit?: boolean }) =>
    request<{ id: number }>(`/api/questions/${questionId}/submissions`, { method: 'POST', body: JSON.stringify(payload) }),

  runAssessment: (submissionId: number) =>
    request<{ run_id: number; total_suggested: number; total_max: number; results: AssessmentCriterionResult[] }>(
      `/api/submissions/${submissionId}/assess`,
      { method: 'POST' },
    ),

  listAssessments: (status?: string) =>
    request<AssessmentSummary[]>(status ? `/api/assessments?status=${encodeURIComponent(status)}` : '/api/assessments'),
  getAssessmentDetail: (runId: number) =>
    request<{
      run_id: number;
      submission: { student_identifier: string; answer_text: string; question_id: number; status: string; total_suggested_marks: number };
      criteria: {
        criterion_name: string;
        max_marks: number;
        similarity: number;
        suggested_marks: number;
        awarded_marks: number | null;
        evidence: string;
        review_required: boolean;
        detected_misconceptions: string;
        matched_keywords: string[];
        partially_matched_keywords: string[];
        missing_keywords: string[];
        reference_coverage: number | null;
        reference_consensus_coverage: number | null;
        reference_unique_coverage: number | null;
      }[];
    }>(`/api/assessments/${runId}`),
  finalizeAssessment: (
    runId: number,
    payload: { edited_marks: { criterion_name: string; marks: number }[]; feedback: string; reviewer_name?: string },
  ) => request<{ final_marks: number; status: string }>(`/api/assessments/${runId}/finalize`, { method: 'POST', body: JSON.stringify(payload) }),
  getAssessmentHistory: (runId: number) =>
    request<{
      run_id: number;
      student_identifier: string;
      answer_text: string;
      question_id: number;
      ai_total: number;
      final_marks: number;
      feedback: string;
      assessed_at: string;
      reviewed_at: string;
      criteria: {
        criterion_name: string;
        max_marks: number;
        suggested_marks: number;
        awarded_marks: number | null;
        evidence: string;
        reference_coverage: number | null;
        reference_consensus_coverage: number | null;
        reference_unique_coverage: number | null;
      }[];
    }>(`/api/assessments/${runId}/history`),

  getAnalytics: () => request<AnalyticsData>('/api/analytics'),
};
