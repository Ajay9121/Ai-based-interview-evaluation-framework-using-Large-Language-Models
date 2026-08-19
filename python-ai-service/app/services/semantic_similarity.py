import logging
import re
import math
from typing import Set

logger = logging.getLogger(__name__)

# Common English stopwords to ignore in token overlap calculations
STOP_WORDS = {
    "a", "about", "above", "after", "again", "against", "all", "am", "an", "and", "any", "are",
    "aren't", "as", "at", "be", "because", "been", "before", "being", "below", "between", "both",
    "but", "by", "can", "can't", "cannot", "could", "couldn't", "did", "didn't", "do", "does",
    "doesn't", "doing", "don't", "down", "during", "each", "few", "for", "from", "further",
    "had", "hadn't", "has", "hasn't", "have", "haven't", "having", "he", "he'd", "he'll", "he's",
    "her", "here", "here's", "hers", "herself", "him", "himself", "his", "how", "how's", "i",
    "i'd", "i'll", "i'm", "i've", "if", "in", "into", "is", "isn't", "it", "it's", "its", "itself",
    "let's", "me", "more", "most", "mustn't", "my", "myself", "no", "nor", "not", "of", "off",
    "on", "once", "only", "or", "other", "ought", "our", "ours", "ourselves", "out", "over", "own",
    "same", "shan't", "she", "she'd", "she'll", "she's", "should", "shouldn't", "so", "some",
    "such", "than", "that", "that's", "the", "their", "theirs", "them", "themselves", "then",
    "there", "there's", "these", "they", "they'd", "they'll", "they're", "they've", "this",
    "those", "through", "to", "too", "under", "until", "up", "very", "was", "wasn't", "we",
    "we'd", "we'll", "we're", "we've", "were", "weren't", "what", "what's", "when", "when's",
    "where", "where's", "which", "while", "who", "who's", "whom", "why", "why's", "with",
    "won't", "would", "wouldn't", "you", "you'd", "you'll", "you're", "you've", "your", "yours",
    "yourself", "yourselves"
}

def _tokenize(text: str) -> list[str]:
    """Tokenize text into lowercase alphanumeric tokens."""
    return re.findall(r'\b[a-zA-Z0-9_+#\.-]+\b', text.lower())

def _get_char_ngrams(text: str, n: int = 3) -> Set[str]:
    """Extract character n-grams for typo and morphological tolerance."""
    clean = re.sub(r'\s+', ' ', text.lower().strip())
    if len(clean) < n:
        return {clean}
    return {clean[i:i+n] for i in range(len(clean) - n + 1)}

def compute_similarity(candidate_answer: str, ideal_answer: str) -> float:
    """
    Compute fast, lightweight semantic similarity between candidate answer and ideal answer.
    Combines:
    1. TF-IDF Cosine Similarity (via scikit-learn or pure Python fallback)
    2. Meaningful keyword recall against ideal key concepts
    3. Character n-gram overlap for phrase similarity

    Returns a score between 0.0 and 100.0 (executes in < 5ms with near-zero RAM).
    """
    if not candidate_answer or not candidate_answer.strip():
        return 0.0
    
    cand_clean = candidate_answer.strip()
    ideal_clean = ideal_answer.strip() if ideal_answer else ""

    # Check for empty or trivial skipped answers
    if cand_clean.lower() in ("no answer provided", "(no answer provided)", "skip", "i don't know", "i do not know"):
        return 0.0

    if not ideal_clean:
        return 50.0

    cand_tokens = _tokenize(cand_clean)
    ideal_tokens = _tokenize(ideal_clean)

    if not cand_tokens or not ideal_tokens:
        return 0.0

    cand_meaningful = [t for t in cand_tokens if t not in STOP_WORDS]
    ideal_meaningful = [t for t in ideal_tokens if t not in STOP_WORDS]

    if not ideal_meaningful:
        ideal_meaningful = ideal_tokens
    if not cand_meaningful:
        cand_meaningful = cand_tokens

    # 1. Try TF-IDF Cosine Similarity via scikit-learn
    cosine_score = 0.0
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        
        vectorizer = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)
        tfidf = vectorizer.fit_transform([cand_clean, ideal_clean])
        sim = cosine_similarity(tfidf[0:1], tfidf[1:2])[0][0]
        cosine_score = float(max(0.0, min(1.0, sim))) * 100.0
    except Exception:
        # Fallback pure-python token cosine
        cand_set = set(cand_meaningful)
        ideal_set = set(ideal_meaningful)
        overlap = len(cand_set.intersection(ideal_set))
        cosine_score = (overlap / math.sqrt(len(cand_set) * len(ideal_set))) * 100.0 if cand_set and ideal_set else 0.0

    # 2. Key Concept Recall (how many key terms in ideal answer did candidate cover)
    cand_set = set(cand_meaningful)
    ideal_set = set(ideal_meaningful)
    recall_score = (len(cand_set.intersection(ideal_set)) / len(ideal_set)) * 100.0 if ideal_set else 0.0

    # 3. N-gram Character Overlap (captures phrasing similarity)
    cand_ngrams = _get_char_ngrams(cand_clean, n=3)
    ideal_ngrams = _get_char_ngrams(ideal_clean, n=3)
    ngram_overlap = len(cand_ngrams.intersection(ideal_ngrams))
    ngram_total = len(cand_ngrams.union(ideal_ngrams))
    ngram_score = (ngram_overlap / ngram_total * 100.0) if ngram_total > 0 else 0.0

    # Combined weighted score (45% TF-IDF cosine, 35% key concept recall, 20% n-gram overlap)
    raw_score = (0.45 * cosine_score) + (0.35 * recall_score) + (0.20 * ngram_score)
    
    # Scale naturally: in technical interviews, matching 50-70% of ideal keywords represents strong knowledge
    scaled_score = min(100.0, raw_score * 1.35)
    
    return round(float(scaled_score), 2)
