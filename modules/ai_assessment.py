
from functools import lru_cache
import re

from sentence_transformers import SentenceTransformer, util


MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


@lru_cache(maxsize=1)
def load_model():
    return SentenceTransformer(MODEL_NAME)


def split_into_sentences(text):
    sentences = re.split(r'(?<=[.!?])\s+', text.strip())
    return [s.strip() for s in sentences if s.strip()]


def assess_answer(student_answer, criteria):

    model = load_model()

    sentences = split_into_sentences(student_answer)

    if not sentences:
        return []

    sentence_embeddings = model.encode(
        sentences,
        convert_to_tensor=True
    )

    results = []

    answer_lower = student_answer.lower()

    for criterion in criteria:

        criterion_name = criterion[0]
        description = criterion[1] or ""
        max_marks = float(criterion[2])
        keywords = criterion[3] or ""
        misconceptions = criterion[4] or "" if len(criterion) > 4 else ""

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

        # Include keywords in semantic comparison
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

        semantic_similarity = float(
            similarities[best_index].item()
        )

        semantic_score = max(
            0.0,
            min(1.0, (semantic_similarity - 0.25) / 0.50)
        )


        # Concept-level matching with partial credit

        matched_keywords = []
        partially_matched_keywords = []
        missing_keywords = []

        concept_scores = []

        for keyword in keyword_list:

            keyword_lower = keyword.lower().strip()

            # First check for direct wording matches
            if keyword_lower in answer_lower:
                matched_keywords.append(keyword)
                concept_scores.append(1.0)
                continue

            # Also check whether all concept words appear
            answer_words = set(re.findall(r"\b\w+\b", answer_lower))
            concept_words = set(re.findall(r"\b\w+\b", keyword_lower))

            if concept_words and concept_words.issubset(answer_words):
                matched_keywords.append(keyword)
                concept_scores.append(1.0)
                continue

            # Compare concept meaning against student sentences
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


        # Calculate concept coverage
        if keyword_list:

            concept_score = (
                sum(concept_scores) / len(keyword_list)
            )

            combined_score = (
                0.65 * semantic_score +
                0.35 * concept_score
            )

        else:

            concept_score = None
            combined_score = semantic_score


        keyword_score = concept_score

        # Calculate final suggested marks
        suggested_marks = round(
            max_marks * combined_score, 2
        )


        # Detect teacher-defined misconceptions
        normalized_answer = " ".join(answer_lower.split())

        detected_misconceptions = [
            phrase for phrase in misconception_list
            if " ".join(phrase.lower().split()) in normalized_answer
        ]

        review_required = (
            semantic_similarity < 0.45
            or (
                keyword_score is not None
                and keyword_score < 0.5
            )
            or bool(detected_misconceptions)
        )

        results.append({

            "criterion": criterion_name,
            "max_marks": max_marks,
            "similarity": round(semantic_similarity, 3),
            "keyword_coverage": round(
                keyword_score, 3
            ) if keyword_score is not None else None,
            "matched_keywords": matched_keywords,
            "partially_matched_keywords": partially_matched_keywords,
            "missing_keywords": missing_keywords,
            "concept_coverage": round(
                concept_score, 3
            ) if concept_score is not None else None,
            "detected_misconceptions": detected_misconceptions,
            "suggested_marks": suggested_marks,
            "evidence": sentences[best_index],
            "review_required": review_required

        })

    return results
