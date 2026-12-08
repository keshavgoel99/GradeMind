
from functools import lru_cache
import logging
import re

from sentence_transformers import SentenceTransformer, CrossEncoder, util

logger = logging.getLogger(__name__)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
NLI_MODEL_NAME = "cross-encoder/nli-deberta-v3-xsmall"

SEMANTIC_WEIGHT = 0.65
CONCEPT_WEIGHT = 0.35
BASE_SCORE_WEIGHT = 0.80
REFERENCE_WEIGHT = 0.20
CONTRADICTION_THRESHOLD = 0.70


@lru_cache(maxsize=1)
def load_model():
    return SentenceTransformer(MODEL_NAME)


@lru_cache(maxsize=1)
def load_nli_model():
    try:
        return CrossEncoder(NLI_MODEL_NAME)
    except Exception as exc:
        logger.warning("Unable to load NLI model %s: %s", NLI_MODEL_NAME, exc)
        return None


def _get_contradiction_index(nli_model):
    config = getattr(getattr(nli_model, "model", None), "config", None)
    id2label = getattr(config, "id2label", None) or {}
    for idx, label in id2label.items():
        if str(label).lower() == "contradiction":
            return int(idx)
    return 0


def detect_contradictions(student_sentences, expected_statement, nli_model):
    """Detect student sentences that directly contradict the expected statement."""
    if nli_model is None or not student_sentences or not expected_statement:
        return []
    if len(str(expected_statement).split()) < 3:
        return []

    unique_sentences = list(dict.fromkeys(student_sentences))
    pairs = [(sentence, expected_statement) for sentence in unique_sentences]

    predictions = nli_model.predict(pairs, apply_softmax=True)
    contradiction_idx = _get_contradiction_index(nli_model)

    contradictions = []
    for sentence, scores in zip(unique_sentences, predictions):
        score_list = [float(s) for s in scores]
        contradiction_score = score_list[contradiction_idx]
        if contradiction_score >= CONTRADICTION_THRESHOLD and contradiction_score == max(score_list):
            contradictions.append({
                "sentence": sentence,
                "confidence": round(contradiction_score, 3),
            })

    return contradictions

def split_into_sentences(text):
    if not text or not text.strip():
        return []

    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]


def normalize_reference_answers(reference_answers):
    """Accept database tuples (id, answer_text) or plain answer strings."""
    normalized = []

    for answer in reference_answers or []:
        if isinstance(answer, str):
            text = answer
        elif isinstance(answer, (tuple, list)) and len(answer) >= 2:
            text = answer[1]
        else:
            continue

        if text and str(text).strip():
            normalized.append(str(text).strip())

    return normalized


def calculate_reference_coverage(
    student_sentences,
    student_embeddings,
    criterion_embedding,
    reference_answers,
    model
):
    """
    Compare the student's answer with the combined teacher references.

    Concepts repeated across different reference answers receive greater
    weight. Concepts appearing in only one answer can still contribute.
    """
    reference_sentences = []

    for answer_index, answer in enumerate(reference_answers):
        for sentence in split_into_sentences(answer):
            reference_sentences.append((answer_index, sentence))

    if not reference_sentences:
        return None, None, None

    reference_texts = [item[1] for item in reference_sentences]

    reference_embeddings = model.encode(
        reference_texts,
        convert_to_tensor=True
    )

    criterion_relevance = util.cos_sim(
        reference_embeddings,
        criterion_embedding
    ).squeeze(1)

    # Keep reference sentences relevant to the current rubric criterion.
    relevant_indices = [
        index
        for index, score in enumerate(criterion_relevance)
        if float(score.item()) >= 0.25
    ]

    if not relevant_indices:
        return None, None, None

    # Compare reference sentences with one another.
    reference_similarity = util.cos_sim(
        reference_embeddings,
        reference_embeddings
    )

    consensus_indices = []
    unique_indices = []

    for index in relevant_indices:
        current_answer_id = reference_sentences[index][0]

        has_support_from_another_answer = False

        for other_index in relevant_indices:
            other_answer_id = reference_sentences[other_index][0]

            if current_answer_id == other_answer_id:
                continue

            similarity = float(
                reference_similarity[index][other_index].item()
            )

            if similarity >= 0.68:
                has_support_from_another_answer = True
                break

        if has_support_from_another_answer:
            consensus_indices.append(index)
        else:
            unique_indices.append(index)

    def score_reference_group(indices):
        if not indices:
            return None

        selected_embeddings = reference_embeddings[indices]

        similarities = util.cos_sim(
            selected_embeddings,
            student_embeddings
        )

        # For each student sentence, find its best reference match.
        best_matches = similarities.max(dim=1).values.tolist()

        # Measure how well the student covers the reference content.
        raw_score = sum(best_matches) / len(best_matches)

        return max(0.0, min(1.0, (raw_score - 0.25) / 0.50))

    consensus_score = score_reference_group(consensus_indices)
    unique_score = score_reference_group(unique_indices)

    if consensus_score is not None and unique_score is not None:
        reference_score = (
            0.70 * consensus_score +
            0.30 * unique_score
        )
    elif consensus_score is not None:
        reference_score = consensus_score
    else:
        reference_score = unique_score

    return reference_score, consensus_score, unique_score


def _clamp01(value):
    return max(0.0, min(1.0, float(value)))


def compute_criterion_score(semantic_similarity, concept_score, reference_score, max_marks):
    """Compute scaled semantic score, combined score in [0, 1], and suggested marks."""
    max_marks = float(max_marks)
    if max_marks <= 0:
        raise ValueError("Criterion max_marks must be positive.")

    semantic_score = _clamp01((float(semantic_similarity) - 0.25) / 0.50)
    if concept_score is not None:
        combined_score = SEMANTIC_WEIGHT * semantic_score + CONCEPT_WEIGHT * _clamp01(concept_score)
    else:
        combined_score = semantic_score
    if reference_score is not None:
        combined_score = BASE_SCORE_WEIGHT * combined_score + REFERENCE_WEIGHT * _clamp01(reference_score)
    combined_score = _clamp01(combined_score)
    return semantic_score, combined_score, round(max_marks * combined_score, 2)


def assess_answer(student_answer, criteria, reference_answers=None):
    """Evaluate a student answer against rubric criteria and optional reference answers."""
    if not criteria:
        return []

    sentences = split_into_sentences(student_answer)
    if not sentences:
        return []

    model = load_model()
    nli_model = load_nli_model()
    reference_answers = normalize_reference_answers(reference_answers)

    sentence_embeddings = model.encode(
        sentences,
        convert_to_tensor=True
    )

    results = []
    answer_lower = student_answer.lower()

    for criterion in criteria:
        if len(criterion) >= 6 and (isinstance(criterion[0], int) or criterion[0] is None):
            criterion_id = criterion[0]
            criterion_name = criterion[1]
            description = criterion[2] or ""
            max_marks = float(criterion[3])
            keywords = criterion[4] or ""
            misconceptions = criterion[5] or ""
        else:
            criterion_id = None
            criterion_name = criterion[0]
            description = criterion[1] or ""
            max_marks = float(criterion[2])
            keywords = criterion[3] or ""
            misconceptions = (
                criterion[4]
                if len(criterion) > 4 and criterion[4]
                else ""
            )

        keyword_list = [
            word.strip().lower()
            for word in keywords.split(",")
            if word.strip()
        ]

        misconception_list = [
            phrase.strip()
            for phrase in misconceptions.split(",")
            if phrase.strip()
        ]

        criterion_text = (
            criterion_name + ". " +
            description + ". " +
            ". ".join(keyword_list)
        )

        criterion_embedding = model.encode(
            criterion_text,
            convert_to_tensor=True
        )

        similarities = util.cos_sim(
            sentence_embeddings,
            criterion_embedding
        )

        best_index = similarities.argmax().item()

        sentence_scores = similarities.squeeze(1).tolist()

        top_matches = sorted(
            sentence_scores,
            reverse=True
        )[:min(3, len(sentence_scores))]

        semantic_similarity = sum(top_matches) / len(top_matches)

        matched_keywords = []
        partially_matched_keywords = []
        missing_keywords = []
        concept_scores = []

        answer_words = set(re.findall(r"\b\w+\b", answer_lower))

        for keyword in keyword_list:
            keyword_lower = keyword.lower().strip()

            if keyword_lower in answer_lower:
                matched_keywords.append(keyword)
                concept_scores.append(1.0)
                continue

            concept_words = set(
                re.findall(r"\b\w+\b", keyword_lower)
            )

            if concept_words and concept_words.issubset(answer_words):
                matched_keywords.append(keyword)
                concept_scores.append(1.0)
                continue

            concept_embedding = model.encode(
                keyword,
                convert_to_tensor=True
            )

            concept_similarities = util.cos_sim(
                sentence_embeddings,
                concept_embedding
            )

            best_concept_similarity = float(
                concept_similarities.max().item()
            )

            if best_concept_similarity >= 0.50:
                matched_keywords.append(keyword)
                concept_scores.append(1.0)

            elif best_concept_similarity >= 0.35:
                partially_matched_keywords.append(keyword)
                concept_scores.append(0.5)

            else:
                missing_keywords.append(keyword)
                concept_scores.append(0.0)

        if keyword_list:
            concept_score = sum(concept_scores) / len(keyword_list)
        else:
            concept_score = None

        keyword_score = concept_score

        # Analyse all teacher reference answers together.
        (
            reference_score,
            reference_consensus_score,
            reference_unique_score
        ) = calculate_reference_coverage(
            sentences,
            sentence_embeddings,
            criterion_embedding,
            reference_answers,
            model
        )

        semantic_score, combined_score, suggested_marks = compute_criterion_score(
            semantic_similarity,
            concept_score,
            reference_score,
            max_marks
        )

        normalized_answer = " ".join(answer_lower.split())

        detected_misconceptions = [
            phrase
            for phrase in misconception_list
            if " ".join(phrase.lower().split()) in normalized_answer
        ]

        expected_statement = f"{criterion_name}. {description}".strip(". ")
        detected_contradictions = detect_contradictions(
            sentences,
            expected_statement,
            nli_model
        )
        for contradiction in detected_contradictions:
            detected_misconceptions.append(
                f"Contradiction: {contradiction['sentence']} ({contradiction['confidence']:.2f})"
            )

        review_required = (
            semantic_similarity < 0.45
            or (
                keyword_score is not None
                and keyword_score < 0.5
            )
            or bool(detected_misconceptions)
        )

        results.append({
            "criterion_id": criterion_id,
            "criterion": criterion_name,
            "max_marks": max_marks,
            "similarity": round(semantic_similarity, 3),
            "keyword_coverage": round(keyword_score, 3)
                if keyword_score is not None else None,
            "matched_keywords": matched_keywords,
            "partially_matched_keywords": partially_matched_keywords,
            "missing_keywords": missing_keywords,
            "concept_coverage": round(concept_score, 3)
                if concept_score is not None else None,
            "reference_coverage": round(reference_score, 3)
                if reference_score is not None else None,
            "reference_consensus_coverage": round(
                reference_consensus_score, 3
            ) if reference_consensus_score is not None else None,
            "reference_unique_coverage": round(
                reference_unique_score, 3
            ) if reference_unique_score is not None else None,
            "detected_misconceptions": detected_misconceptions,
            "detected_contradictions": detected_contradictions,
            "suggested_marks": suggested_marks,
            "evidence": sentences[best_index],
            "review_required": review_required
        })

    return results
