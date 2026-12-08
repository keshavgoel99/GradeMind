import { BrowserRouter, Route, Routes } from 'react-router-dom';
import { Layout } from './components/Layout';
import { AiAssessmentPage } from './pages/AiAssessmentPage';
import { AnalyticsPage } from './pages/AnalyticsPage';
import { AnswerSubmissionPage } from './pages/AnswerSubmissionPage';
import { AssessmentHistoryPage } from './pages/AssessmentHistoryPage';
import { CreateExamPage } from './pages/CreateExamPage';
import { DashboardPage } from './pages/DashboardPage';
import { RubricBuilderPage } from './pages/RubricBuilderPage';
import { RubricReviewPage } from './pages/RubricReviewPage';
import { TeacherReviewPage } from './pages/TeacherReviewPage';

export function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/exams/new" element={<CreateExamPage />} />
          <Route path="/rubrics" element={<RubricBuilderPage />} />
          <Route path="/rubric-review" element={<RubricReviewPage />} />
          <Route path="/submissions" element={<AnswerSubmissionPage />} />
          <Route path="/assess" element={<AiAssessmentPage />} />
          <Route path="/review" element={<TeacherReviewPage />} />
          <Route path="/history" element={<AssessmentHistoryPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  );
}
export default App;
