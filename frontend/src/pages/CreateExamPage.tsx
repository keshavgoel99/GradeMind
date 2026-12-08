import { useState, type FormEvent } from 'react';
import { api } from '../api/client';
import { Notice, PageHeader } from '../components/UI';

export function CreateExamPage() {
  const [examName, setExamName] = useState('');
  const [subject, setSubject] = useState('');
  const [className, setClassName] = useState('');
  const [mode, setMode] = useState<'Individual' | 'Collaborative'>('Individual');
  const [requiredApprovals, setRequiredApprovals] = useState(2);
  const [totalMarks, setTotalMarks] = useState(100);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    if (!examName.trim() || !subject.trim() || !className.trim()) {
      setError('Please fill in all required fields.');
      return;
    }
    setSubmitting(true);
    try {
      await api.createExam({
        exam_name: examName.trim(),
        subject: subject.trim(),
        class_name: className.trim(),
        assessment_mode: mode,
        total_marks: totalMarks,
        required_approvals: mode === 'Collaborative' ? requiredApprovals : 1,
      });
      setSuccess('Exam saved successfully.');
      setExamName('');
      setSubject('');
      setClassName('');
    } catch (err) {
      setError((err as Error).message);
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="page-transition">
      <PageHeader title="Create New Exam" subtitle="Define examination metadata and rubric approval governance." />

      <form className="surface-card form-stack" onSubmit={handleSubmit}>
        {error && <Notice tone="error">{error}</Notice>}
        {success && <Notice tone="success">{success}</Notice>}

        <label className="field">
          <span className="field-label">Exam Name</span>
          <input className="field-control" value={examName} onChange={(e) => setExamName(e.target.value)} placeholder="Midterm Assessment" />
        </label>

        <div className="form-grid-2">
          <label className="field">
            <span className="field-label">Subject</span>
            <input className="field-control" value={subject} onChange={(e) => setSubject(e.target.value)} placeholder="Computer Science" />
          </label>
          <label className="field">
            <span className="field-label">Class / Semester</span>
            <input className="field-control" value={className} onChange={(e) => setClassName(e.target.value)} placeholder="Semester 4" />
          </label>
        </div>

        <div className="form-grid-2">
          <label className="field">
            <span className="field-label">Assessment Mode</span>
            <select className="field-control" value={mode} onChange={(e) => setMode(e.target.value as 'Individual' | 'Collaborative')}>
              <option value="Individual">Individual</option>
              <option value="Collaborative">Collaborative</option>
            </select>
          </label>
          <label className="field">
            <span className="field-label">Total Marks</span>
            <input className="field-control" type="number" min={1} max={500} value={totalMarks} onChange={(e) => setTotalMarks(Number(e.target.value))} />
          </label>
        </div>

        {mode === 'Collaborative' && (
          <label className="field">
            <span className="field-label">Required Teacher Approvals</span>
            <input className="field-control" type="number" min={2} max={20} value={requiredApprovals} onChange={(e) => setRequiredApprovals(Number(e.target.value))} />
          </label>
        )}

        <div>
          <button type="submit" className="btn btn-primary" disabled={submitting}>
            {submitting ? 'Saving...' : 'Create Exam'}
          </button>
        </div>
      </form>
    </div>
  );
}
