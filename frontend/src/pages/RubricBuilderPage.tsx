import { useEffect, useState, type FormEvent } from 'react';
import { api, type Criterion, type Exam, type Question, type ReferenceAnswer } from '../api/client';
import { DataState, Notice, PageHeader } from '../components/UI';

export function RubricBuilderPage() {
  const [exams, setExams] = useState<Exam[]>([]);
  const [examId, setExamId] = useState<number | ''>('');
  const [questions, setQuestions] = useState<Question[]>([]);
  const [questionId, setQuestionId] = useState<number | ''>('');
  const [criteria, setCriteria] = useState<Criterion[]>([]);
  const [references, setReferences] = useState<ReferenceAnswer[]>([]);

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ tone: 'success' | 'error'; text: string } | null>(null);

  // Add Question
  const [qNum, setQNum] = useState(1);
  const [qText, setQText] = useState('');
  const [qMarks, setQMarks] = useState(10);

  // Edit Question
  const [eqNum, setEqNum] = useState(1);
  const [eqText, setEqText] = useState('');
  const [eqMarks, setEqMarks] = useState(10);

  // Add Criterion
  const [cName, setCName] = useState('');
  const [cDesc, setCDesc] = useState('');
  const [cMarks, setCMarks] = useState(2);
  const [cKeywords, setCKeywords] = useState('');
  const [cMisconceptions, setCMisconceptions] = useState('');

  // Edit Criterion
  const [editCritId, setEditCritId] = useState<number | ''>('');
  const [ecName, setEcName] = useState('');
  const [ecDesc, setEcDesc] = useState('');
  const [ecMarks, setEcMarks] = useState(2);
  const [ecKeywords, setEcKeywords] = useState('');
  const [ecMisconceptions, setEcMisconceptions] = useState('');

  // Reference Answers
  const [refText, setRefText] = useState('');
  const [editRefId, setEditRefId] = useState<number | ''>('');
  const [editRefText, setEditRefText] = useState('');

  useEffect(() => {
    api
      .listExams()
      .then((list) => {
        setExams(list);
        if (list.length > 0) setExamId(list[0].id);
      })
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    if (!examId) return;
    api
      .listQuestions(Number(examId))
      .then((qs) => {
        setQuestions(qs);
        if (qs.length > 0) {
          setQuestionId(qs[0].id);
        } else {
          setQuestionId('');
          setCriteria([]);
          setReferences([]);
        }
      })
      .catch((err: Error) => setError(err.message));
  }, [examId]);

  useEffect(() => {
    if (!questionId) return;
    const selected = questions.find((q) => q.id === Number(questionId));
    if (selected) {
      setEqNum(selected.question_number);
      setEqText(selected.question_text);
      setEqMarks(selected.max_marks);
    }
    Promise.all([api.listCriteria(Number(questionId)), api.listReferences(Number(questionId))])
      .then(([crits, refs]) => {
        setCriteria(crits);
        if (crits.length > 0) {
          setEditCritId(crits[0].id);
          setEcName(crits[0].criterion_name);
          setEcDesc(crits[0].description);
          setEcMarks(crits[0].max_marks);
          setEcKeywords(crits[0].keywords);
          setEcMisconceptions(crits[0].misconceptions);
        } else {
          setEditCritId('');
        }
        setReferences(refs);
        if (refs.length > 0) {
          setEditRefId(refs[0].id);
          setEditRefText(refs[0].answer_text);
        } else {
          setEditRefId('');
        }
      })
      .catch((err: Error) => setError(err.message));
  }, [questionId, questions]);

  async function refreshQuestions(selectId?: number) {
    if (!examId) return;
    const qs = await api.listQuestions(Number(examId));
    setQuestions(qs);
    if (selectId) setQuestionId(selectId);
    else if (qs.length > 0 && !qs.some((q) => q.id === Number(questionId))) setQuestionId(qs[0].id);
  }

  async function refreshCriteriaAndRefs() {
    if (!questionId) return;
    const [crits, refs] = await Promise.all([api.listCriteria(Number(questionId)), api.listReferences(Number(questionId))]);
    setCriteria(crits);
    setReferences(refs);
  }

  async function handleAddQuestion(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      const res = await api.createQuestion(Number(examId), {
        question_number: qNum,
        question_text: qText,
        max_marks: qMarks,
      });
      setQText('');
      setFeedback({ tone: 'success', text: 'Question saved.' });
      await refreshQuestions(res.id);
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleUpdateQuestion(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.updateQuestion(Number(questionId), {
        question_number: eqNum,
        question_text: eqText,
        max_marks: eqMarks,
      });
      setFeedback({ tone: 'success', text: 'Question updated.' });
      await refreshQuestions(Number(questionId));
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleAddCriterion(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.createCriterion(Number(questionId), {
        criterion_name: cName,
        description: cDesc,
        max_marks: cMarks,
        keywords: cKeywords,
        misconceptions: cMisconceptions,
      });
      setCName('');
      setCDesc('');
      setCKeywords('');
      setCMisconceptions('');
      setFeedback({ tone: 'success', text: 'Criterion added.' });
      await refreshCriteriaAndRefs();
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleUpdateCriterion(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.updateCriterion(Number(editCritId), {
        criterion_name: ecName,
        description: ecDesc,
        max_marks: ecMarks,
        keywords: ecKeywords,
        misconceptions: ecMisconceptions,
      });
      setFeedback({ tone: 'success', text: 'Criterion updated.' });
      await refreshCriteriaAndRefs();
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleAddRef(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.createReference(Number(questionId), refText);
      setRefText('');
      setFeedback({ tone: 'success', text: 'Reference answer saved.' });
      await refreshCriteriaAndRefs();
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  async function handleUpdateRef(e: FormEvent) {
    e.preventDefault();
    setFeedback(null);
    try {
      await api.updateReference(Number(editRefId), editRefText);
      setFeedback({ tone: 'success', text: 'Reference answer updated.' });
      await refreshCriteriaAndRefs();
    } catch (err) {
      setFeedback({ tone: 'error', text: (err as Error).message });
    }
  }

  const selectedQuestion = questions.find((q) => q.id === Number(questionId));
  const allocatedMarks = criteria.reduce((sum, c) => sum + c.max_marks, 0);

  return (
    <div className="page-transition">
      <PageHeader title="Rubric Builder" subtitle="Configure exam questions, marking criteria, misconceptions, and reference answers." />

      <DataState loading={loading} error={error} empty={exams.length === 0} emptyMessage="Please create an exam first." data={exams}>
        {(examList) => (
          <div className="form-stack">
            {feedback && <Notice tone={feedback.tone}>{feedback.text}</Notice>}

            <label className="field">
              <span className="field-label">Select Examination</span>
              <select className="field-control" value={examId} onChange={(e) => setExamId(Number(e.target.value))}>
                {examList.map((ex) => (
                  <option key={ex.id} value={ex.id}>{ex.exam_name}</option>
                ))}
              </select>
            </label>

            <form className="surface-card form-stack" onSubmit={handleAddQuestion}>
              <h2 className="section-title" style={{ margin: 0 }}>1. Add Question</h2>
              <div className="form-grid-2">
                <label className="field">
                  <span className="field-label">Question Number</span>
                  <input className="field-control" type="number" min={1} value={qNum} onChange={(e) => setQNum(Number(e.target.value))} />
                </label>
                <label className="field">
                  <span className="field-label">Maximum Marks</span>
                  <input className="field-control" type="number" min={1} step={0.5} value={qMarks} onChange={(e) => setQMarks(Number(e.target.value))} />
                </label>
              </div>
              <label className="field">
                <span className="field-label">Question Description</span>
                <textarea className="field-control" value={qText} onChange={(e) => setQText(e.target.value)} />
              </label>
              <div>
                <button type="submit" className="btn btn-primary">Save Question</button>
              </div>
            </form>

            {questions.length === 0 ? (
              <Notice tone="info">Add your first question to start building its rubric.</Notice>
            ) : (
              <>
                <label className="field">
                  <span className="field-label">2. Select Question</span>
                  <select className="field-control" value={questionId} onChange={(e) => setQuestionId(Number(e.target.value))}>
                    {questions.map((q) => (
                      <option key={q.id} value={q.id}>Q{q.question_number}: {q.question_text.slice(0, 60)}</option>
                    ))}
                  </select>
                </label>

                {selectedQuestion && (
                  <>
                    <form className="surface-card form-stack" onSubmit={handleUpdateQuestion}>
                      <h2 className="section-title" style={{ margin: 0 }}>3. Edit Existing Question</h2>
                      <div className="form-grid-2">
                        <label className="field">
                          <span className="field-label">Question Number</span>
                          <input className="field-control" type="number" min={1} value={eqNum} onChange={(e) => setEqNum(Number(e.target.value))} />
                        </label>
                        <label className="field">
                          <span className="field-label">Question Maximum Marks</span>
                          <input className="field-control" type="number" min={1} step={0.5} value={eqMarks} onChange={(e) => setEqMarks(Number(e.target.value))} />
                        </label>
                      </div>
                      <label className="field">
                        <span className="field-label">Question Text</span>
                        <textarea className="field-control" value={eqText} onChange={(e) => setEqText(e.target.value)} />
                      </label>
                      <div>
                        <button type="submit" className="btn btn-secondary">Update Question</button>
                      </div>
                    </form>

                    <form className="surface-card form-stack" onSubmit={handleAddCriterion}>
                      <div className="row-gap" style={{ justifyContent: 'space-between' }}>
                        <h2 className="section-title" style={{ margin: 0 }}>4. Define Marking Criteria</h2>
                        <span className="muted">Allocated: {allocatedMarks} / {selectedQuestion.max_marks} marks</span>
                      </div>
                      <div className="form-grid-2">
                        <label className="field">
                          <span className="field-label">Criterion Name</span>
                          <input className="field-control" value={cName} onChange={(e) => setCName(e.target.value)} />
                        </label>
                        <label className="field">
                          <span className="field-label">Marks</span>
                          <input className="field-control" type="number" min={0.5} step={0.5} max={selectedQuestion.max_marks} value={cMarks} onChange={(e) => setCMarks(Number(e.target.value))} />
                        </label>
                      </div>
                      <label className="field">
                        <span className="field-label">Description</span>
                        <textarea className="field-control" value={cDesc} onChange={(e) => setCDesc(e.target.value)} />
                      </label>
                      <label className="field">
                        <span className="field-label">Important Concepts (comma separated)</span>
                        <input className="field-control" value={cKeywords} onChange={(e) => setCKeywords(e.target.value)} />
                      </label>
                      <label className="field">
                        <span className="field-label">Common Misconceptions (comma separated)</span>
                        <textarea className="field-control" value={cMisconceptions} onChange={(e) => setCMisconceptions(e.target.value)} />
                      </label>
                      <div>
                        <button type="submit" className="btn btn-primary">Add Criterion</button>
                      </div>
                    </form>

                    {criteria.length > 0 && (
                      <form className="surface-card form-stack" onSubmit={handleUpdateCriterion}>
                        <h2 className="section-title" style={{ margin: 0 }}>5. Edit Existing Criteria</h2>
                        <label className="field">
                          <span className="field-label">Select Criterion</span>
                          <select
                            className="field-control"
                            value={editCritId}
                            onChange={(e) => {
                              const id = Number(e.target.value);
                              setEditCritId(id);
                              const item = criteria.find((c) => c.id === id);
                              if (item) {
                                setEcName(item.criterion_name);
                                setEcDesc(item.description);
                                setEcMarks(item.max_marks);
                                setEcKeywords(item.keywords);
                                setEcMisconceptions(item.misconceptions);
                              }
                            }}
                          >
                            {criteria.map((c) => (
                              <option key={c.id} value={c.id}>{c.criterion_name} ({c.max_marks} marks)</option>
                            ))}
                          </select>
                        </label>
                        <div className="form-grid-2">
                          <label className="field">
                            <span className="field-label">Criterion Name</span>
                            <input className="field-control" value={ecName} onChange={(e) => setEcName(e.target.value)} />
                          </label>
                          <label className="field">
                            <span className="field-label">Maximum Marks</span>
                            <input className="field-control" type="number" min={0.5} step={0.5} value={ecMarks} onChange={(e) => setEcMarks(Number(e.target.value))} />
                          </label>
                        </div>
                        <label className="field">
                          <span className="field-label">Description</span>
                          <textarea className="field-control" value={ecDesc} onChange={(e) => setEcDesc(e.target.value)} />
                        </label>
                        <label className="field">
                          <span className="field-label">Keywords</span>
                          <input className="field-control" value={ecKeywords} onChange={(e) => setEcKeywords(e.target.value)} />
                        </label>
                        <label className="field">
                          <span className="field-label">Common Misconceptions</span>
                          <textarea className="field-control" value={ecMisconceptions} onChange={(e) => setEcMisconceptions(e.target.value)} />
                        </label>
                        <div>
                          <button type="submit" className="btn btn-secondary">Save Rubric Changes</button>
                        </div>
                      </form>
                    )}

                    <div className="surface-card form-stack">
                      <h2 className="section-title" style={{ margin: 0 }}>6. Reference Answers ({references.length})</h2>
                      {references.length > 0 && (
                        <form className="form-stack" onSubmit={handleUpdateRef}>
                          <label className="field">
                            <span className="field-label">Edit Reference Answer</span>
                            <select
                              className="field-control"
                              value={editRefId}
                              onChange={(e) => {
                                const id = Number(e.target.value);
                                setEditRefId(id);
                                const found = references.find((r) => r.id === id);
                                if (found) setEditRefText(found.answer_text);
                              }}
                            >
                              {references.map((r) => (
                                <option key={r.id} value={r.id}>Reference #{r.id}</option>
                              ))}
                            </select>
                          </label>
                          <textarea className="field-control" value={editRefText} onChange={(e) => setEditRefText(e.target.value)} />
                          <div>
                            <button type="submit" className="btn btn-secondary">Update Reference Answer</button>
                          </div>
                        </form>
                      )}

                      <form className="form-stack" onSubmit={handleAddRef}>
                        <label className="field">
                          <span className="field-label">Add Teacher-Approved Reference Answer</span>
                          <textarea className="field-control" value={refText} onChange={(e) => setRefText(e.target.value)} />
                        </label>
                        <div>
                          <button type="submit" className="btn btn-primary">Save Reference Answer</button>
                        </div>
                      </form>
                    </div>
                  </>
                )}
              </>
            )}
          </div>
        )}
      </DataState>
    </div>
  );
}
