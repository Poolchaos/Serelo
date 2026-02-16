# Copyright (c) 2024-2025 ARTEMIS INNOVATIONS (PTY) LTD
# All Rights Reserved
#
# This software is the confidential and proprietary information of
# ARTEMIS INNOVATIONS (PTY) LTD.

"""
Internal SEO Analysis Engine (Phase 1)

Provides on-page SEO scoring for generated content.
Does NOT include SERP analysis or competitor data (that's Phase 3).

Analyzes:
1. Readability (Flesch Reading Ease)
2. Keyword Density & Distribution
3. Structure (Headings, Paragraphs)
4. Content Length
5. Internal Linking Opportunities
"""
import re
import logging
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass

logger = logging.getLogger(__name__)


def extract_keywords_from_title(title: str, max_keywords: int = 3) -> List[str]:
    """
    Extract potential target keywords from title intelligently.

    Uses a simple but effective approach:
    1. Remove common stop words
    2. Extract 2-3 word phrases (most common keyword pattern)
    3. Return ranked suggestions

    Args:
        title: Post title
        max_keywords: Maximum number of keyword suggestions to return

    Returns:
        List of suggested keywords, ordered by relevance
    """
    if not title or not title.strip():
        return []

    # Common stop words to remove
    stop_words = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'are', 'was', 'were', 'be',
        'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did', 'will',
        'would', 'should', 'could', 'may', 'might', 'can', 'must', 'that',
        'this', 'these', 'those', 'what', 'which', 'who', 'when', 'where',
        'why', 'how', 'your', 'you', 'we', 'our', 'their', 'his', 'her', 'its'
    }

    # Clean and tokenize
    title_lower = title.lower().strip()
    # Remove punctuation except hyphens (important for compound words)
    cleaned = re.sub(r'[^\w\s-]', '', title_lower)
    words = [w for w in cleaned.split() if w and w not in stop_words]

    if not words:
        # Fallback to original title if all words were stop words
        return [title.strip()]

    suggestions = []

    # Strategy 1: 2-3 word phrases (most common for target keywords)
    if len(words) >= 2:
        # First 2 words
        suggestions.append(' '.join(words[:2]))

        # First 3 words (if available)
        if len(words) >= 3:
            suggestions.append(' '.join(words[:3]))

        # Middle 2 words (if article has 4+ words)
        if len(words) >= 4:
            suggestions.append(' '.join(words[1:3]))

    # Strategy 2: Single most important word (if title is short)
    if len(words) == 1:
        suggestions.append(words[0])

    # Strategy 3: Full phrase for very short titles
    if len(words) <= 4:
        suggestions.append(' '.join(words))

    # Remove duplicates while preserving order
    seen = set()
    unique_suggestions = []
    for kw in suggestions:
        if kw not in seen and len(kw) > 2:  # Exclude very short keywords
            seen.add(kw)
            unique_suggestions.append(kw)

    return unique_suggestions[:max_keywords]


@dataclass
class SEOAnalysisResult:
    """Result of internal SEO analysis."""
    overall_score: float  # 0-100
    readability_score: float  # 0-100
    keyword_score: float  # 0-100
    structure_score: float  # 0-100
    length_score: float  # 0-100

    # Detailed metrics
    flesch_reading_ease: float  # Raw Flesch score (0-100, higher = easier)
    reading_level: str  # "Very Easy", "Easy", "Standard", "Difficult", "Very Difficult"

    keyword_density: float  # Percentage (0-100)
    keyword_count: int
    keyword_in_title: bool
    keyword_in_first_paragraph: bool
    keyword_in_headings: int  # Count of H2/H3 with keyword

    heading_count: Dict[str, int]  # {"h1": 1, "h2": 3, "h3": 5}
    paragraph_count: int
    sentence_count: int
    word_count: int

    avg_sentence_length: float  # Words per sentence
    avg_paragraph_length: float  # Sentences per paragraph

    # Actionable recommendations
    recommendations: List[str]
    warnings: List[str]

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        return {
            "overallScore": round(self.overall_score, 1),
            "readabilityScore": round(self.readability_score, 1),
            "keywordScore": round(self.keyword_score, 1),
            "structureScore": round(self.structure_score, 1),
            "lengthScore": round(self.length_score, 1),
            "fleschReadingEase": round(self.flesch_reading_ease, 1),
            "readingLevel": self.reading_level,
            "keywordDensity": round(self.keyword_density, 2),
            "keywordCount": self.keyword_count,
            "keywordInTitle": self.keyword_in_title,
            "keywordInFirstParagraph": self.keyword_in_first_paragraph,
            "keywordInHeadings": self.keyword_in_headings,
            "headingCount": self.heading_count,
            "paragraphCount": self.paragraph_count,
            "sentenceCount": self.sentence_count,
            "wordCount": self.word_count,
            "avgSentenceLength": round(self.avg_sentence_length, 1),
            "avgParagraphLength": round(self.avg_paragraph_length, 1),
            "recommendations": self.recommendations,
            "warnings": self.warnings,
        }


class SEOAnalyzer:
    """Internal SEO analysis engine."""

    def __init__(self):
        """Initialize the analyzer."""
        pass

    def analyze(
        self,
        content: str,
        title: Optional[str] = None,
        target_keyword: Optional[str] = None
    ) -> SEOAnalysisResult:
        """
        Analyze content for SEO quality.

        Args:
            content: Markdown content to analyze
            title: Post title (optional)
            target_keyword: Target keyword for analysis (optional)

        Returns:
            SEOAnalysisResult with scores and recommendations
        """
        # Extract plain text (remove markdown formatting)
        plain_text = self._extract_plain_text(content)

        # Calculate basic metrics
        word_count = self._count_words(plain_text)
        sentence_count = self._count_sentences(plain_text)
        paragraph_count = self._count_paragraphs(content)

        # Calculate readability
        flesch_score = self._calculate_flesch_reading_ease(plain_text, word_count, sentence_count)
        reading_level = self._get_reading_level(flesch_score)
        readability_score = self._normalize_flesch_to_score(flesch_score)

        # Analyze structure
        heading_count = self._count_headings(content)
        structure_score = self._calculate_structure_score(
            heading_count, paragraph_count, word_count
        )

        # Calculate length score
        length_score = self._calculate_length_score(word_count)

        # Keyword analysis (if target keyword provided)
        if target_keyword:
            keyword_metrics = self._analyze_keyword(
                content, plain_text, title, target_keyword
            )
            keyword_score = keyword_metrics["score"]
        else:
            keyword_metrics = {
                "score": 100.0,  # No penalty if no keyword specified
                "density": 0.0,
                "count": 0,
                "in_title": False,
                "in_first_para": False,
                "in_headings": 0,
            }
            keyword_score = 100.0

        # Calculate overall score (weighted average)
        overall_score = (
            readability_score * 0.30 +
            keyword_score * 0.25 +
            structure_score * 0.25 +
            length_score * 0.20
        )

        # Generate recommendations
        recommendations, warnings = self._generate_recommendations(
            flesch_score=flesch_score,
            keyword_metrics=keyword_metrics,
            heading_count=heading_count,
            word_count=word_count,
            sentence_count=sentence_count,
            paragraph_count=paragraph_count,
            target_keyword=target_keyword,
        )

        # Calculate averages
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
        avg_paragraph_length = sentence_count / paragraph_count if paragraph_count > 0 else 0

        return SEOAnalysisResult(
            overall_score=overall_score,
            readability_score=readability_score,
            keyword_score=keyword_score,
            structure_score=structure_score,
            length_score=length_score,
            flesch_reading_ease=flesch_score,
            reading_level=reading_level,
            keyword_density=keyword_metrics["density"],
            keyword_count=keyword_metrics["count"],
            keyword_in_title=keyword_metrics["in_title"],
            keyword_in_first_paragraph=keyword_metrics["in_first_para"],
            keyword_in_headings=keyword_metrics["in_headings"],
            heading_count=heading_count,
            paragraph_count=paragraph_count,
            sentence_count=sentence_count,
            word_count=word_count,
            avg_sentence_length=avg_sentence_length,
            avg_paragraph_length=avg_paragraph_length,
            recommendations=recommendations,
            warnings=warnings,
        )

    def _extract_plain_text(self, markdown: str) -> str:
        """Remove markdown formatting to get plain text."""
        # Remove code blocks
        text = re.sub(r'```[\s\S]*?```', '', markdown)
        # Remove inline code
        text = re.sub(r'`[^`]+`', '', text)
        # Remove links but keep text
        text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
        # Remove images
        text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', '', text)
        # Remove markdown formatting
        text = re.sub(r'[*_~#]+', '', text)
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        return text.strip()

    def _count_words(self, text: str) -> int:
        """Count words in text."""
        words = re.findall(r'\b\w+\b', text)
        return len(words)

    def _count_sentences(self, text: str) -> int:
        """Count sentences in text."""
        # Split on sentence-ending punctuation
        sentences = re.split(r'[.!?]+', text)
        # Filter out empty strings
        sentences = [s for s in sentences if s.strip()]
        return max(len(sentences), 1)  # At least 1 to avoid division by zero

    def _count_paragraphs(self, markdown: str) -> int:
        """Count paragraphs in markdown."""
        # Split on double newlines
        paragraphs = re.split(r'\n\s*\n', markdown)
        # Filter out empty strings and headings
        paragraphs = [p for p in paragraphs if p.strip() and not p.strip().startswith('#')]
        return max(len(paragraphs), 1)

    def _count_headings(self, markdown: str) -> Dict[str, int]:
        """Count headings by level."""
        counts = {"h1": 0, "h2": 0, "h3": 0, "h4": 0, "h5": 0, "h6": 0}

        for line in markdown.split('\n'):
            line = line.strip()
            if line.startswith('#'):
                level = len(re.match(r'^#+', line).group())
                if level <= 6:
                    counts[f"h{level}"] += 1

        return counts

    def _calculate_flesch_reading_ease(
        self, text: str, word_count: int, sentence_count: int
    ) -> float:
        """
        Calculate Flesch Reading Ease score.

        Formula: 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)

        Score interpretation:
        90-100: Very Easy (5th grade)
        80-89: Easy (6th grade)
        70-79: Fairly Easy (7th grade)
        60-69: Standard (8th-9th grade)
        50-59: Fairly Difficult (10th-12th grade)
        30-49: Difficult (College)
        0-29: Very Difficult (College graduate)
        """
        if word_count == 0 or sentence_count == 0:
            return 0.0

        # Count syllables
        syllable_count = self._count_syllables(text)

        # Flesch formula
        words_per_sentence = word_count / sentence_count
        syllables_per_word = syllable_count / word_count

        score = 206.835 - (1.015 * words_per_sentence) - (84.6 * syllables_per_word)

        # Clamp to 0-100
        return max(0.0, min(100.0, score))

    def _count_syllables(self, text: str) -> int:
        """
        Estimate syllable count in text.

        This is a simplified algorithm:
        - Count vowel groups (consecutive vowels = 1 syllable)
        - Subtract silent 'e' at end of words
        - Every word has at least 1 syllable
        """
        words = re.findall(r'\b\w+\b', text.lower())
        total_syllables = 0

        for word in words:
            # Count vowel groups
            vowel_groups = len(re.findall(r'[aeiouy]+', word))

            # Subtract silent 'e'
            if word.endswith('e') and len(word) > 2:
                vowel_groups -= 1

            # At least 1 syllable per word
            syllables = max(1, vowel_groups)
            total_syllables += syllables

        return total_syllables

    def _get_reading_level(self, flesch_score: float) -> str:
        """Convert Flesch score to reading level description."""
        if flesch_score >= 90:
            return "Very Easy"
        elif flesch_score >= 80:
            return "Easy"
        elif flesch_score >= 70:
            return "Fairly Easy"
        elif flesch_score >= 60:
            return "Standard"
        elif flesch_score >= 50:
            return "Fairly Difficult"
        elif flesch_score >= 30:
            return "Difficult"
        else:
            return "Very Difficult"

    def _normalize_flesch_to_score(self, flesch_score: float) -> float:
        """
        Convert Flesch Reading Ease to 0-100 SEO score.

        Target: 60-80 (Standard to Fairly Easy) = optimal
        Above 80 = may be too simple
        Below 60 = may be too complex (but B2B content naturally scores 30-50)

        Uses 1.0x penalty per point below 60 (softened for professional/B2B content
        which inherently uses multi-syllable domain vocabulary).
        """
        if 60 <= flesch_score <= 80:
            # Optimal range
            return 100.0
        elif flesch_score > 80:
            # Too simple - slight penalty
            excess = flesch_score - 80
            return max(80.0, 100.0 - (excess * 0.5))
        else:
            # Too complex - linear penalty (1.0x, softened for B2B content)
            deficit = 60 - flesch_score
            return max(0.0, 100.0 - (deficit * 1.0))

    def _calculate_structure_score(
        self, heading_count: Dict[str, int], paragraph_count: int, word_count: int
    ) -> float:
        """
        Calculate structure score based on heading hierarchy and paragraph density.

        Good structure:
        - 1 H1 (optional, often the title)
        - Multiple H2s (main sections)
        - H3s for subsections
        - Paragraphs every 100-300 words
        """
        score = 100.0

        # Check H1 count (should be 0-1)
        h1_count = heading_count.get("h1", 0)
        if h1_count > 1:
            score -= 10  # Multiple H1s is bad for SEO

        # Check H2 count (should have at least 2-3 for articles)
        h2_count = heading_count.get("h2", 0)
        if word_count > 500:
            if h2_count == 0:
                score -= 20  # No structure
            elif h2_count == 1:
                score -= 10  # Minimal structure
            # Optimal: 2-6 H2s

        # Check heading hierarchy
        h3_count = heading_count.get("h3", 0)
        if h3_count > h2_count * 3:
            score -= 10  # Too many subsections without main sections

        # Check paragraph density (words per paragraph)
        if paragraph_count > 0:
            words_per_para = word_count / paragraph_count
            if words_per_para > 300:
                score -= 15  # Paragraphs too long
            elif words_per_para < 30:
                score -= 10  # Paragraphs too short

        return max(0.0, score)

    def _calculate_length_score(self, word_count: int) -> float:
        """
        Calculate score based on content length.

        Optimal ranges:
        - Short posts (300-600): 80-100
        - Medium posts (600-1500): 100
        - Long posts (1500-2500): 100
        - Very long (2500+): 90-100
        """
        if 600 <= word_count <= 2500:
            return 100.0
        elif 300 <= word_count < 600:
            # Scale from 80 to 100
            return 80.0 + ((word_count - 300) / 300) * 20
        elif word_count < 300:
            # Penalty for very short content
            return (word_count / 300) * 80
        else:
            # word_count > 2500
            # Slight penalty for very long content
            excess = word_count - 2500
            return max(90.0, 100.0 - (excess / 1000) * 5)

    def _analyze_keyword(
        self,
        markdown: str,
        plain_text: str,
        title: Optional[str],
        target_keyword: str
    ) -> Dict:
        """
        Analyze keyword usage and placement.

        Returns dict with:
        - score: 0-100
        - density: percentage
        - count: occurrences
        - in_title: bool
        - in_first_para: bool
        - in_headings: count
        """
        keyword_lower = target_keyword.lower()
        text_lower = plain_text.lower()

        # Count keyword occurrences
        keyword_count = text_lower.count(keyword_lower)

        # Calculate density
        word_count = self._count_words(plain_text)
        keyword_words = len(keyword_lower.split())
        density = (keyword_count * keyword_words / word_count * 100) if word_count > 0 else 0

        # Check title
        in_title = False
        if title:
            in_title = keyword_lower in title.lower()

        # Check first paragraph
        paragraphs = re.split(r'\n\s*\n', markdown)
        first_para = paragraphs[0] if paragraphs else ""
        in_first_para = keyword_lower in first_para.lower()

        # Check headings
        in_headings = 0
        for line in markdown.split('\n'):
            if line.strip().startswith('#'):
                if keyword_lower in line.lower():
                    in_headings += 1

        # Calculate score
        score = 0.0

        # Keyword density score (optimal: 0.5-2.5%)
        if 0.5 <= density <= 2.5:
            score += 40
        elif density > 0:
            # Penalty for too low or too high
            if density < 0.5:
                score += 40 * (density / 0.5)
            else:
                # Too high (keyword stuffing)
                score += max(10, 40 - ((density - 2.5) * 10))

        # Placement bonuses
        if in_title:
            score += 20
        if in_first_para:
            score += 20
        if in_headings > 0:
            score += min(20, in_headings * 10)

        return {
            "score": min(100.0, score),
            "density": density,
            "count": keyword_count,
            "in_title": in_title,
            "in_first_para": in_first_para,
            "in_headings": in_headings,
        }

    def _generate_recommendations(
        self,
        flesch_score: float,
        keyword_metrics: Dict,
        heading_count: Dict[str, int],
        word_count: int,
        sentence_count: int,
        paragraph_count: int,
        target_keyword: Optional[str],
    ) -> Tuple[List[str], List[str]]:
        """
        Generate actionable recommendations and warnings.

        Returns:
            (recommendations, warnings)
        """
        recommendations = []
        warnings = []

        # Readability recommendations
        if flesch_score < 60:
            recommendations.append(
                "🎯 Improve readability: Use shorter sentences and simpler words. "
                "Target reading level: 8th-9th grade."
            )
        elif flesch_score > 80:
            recommendations.append(
                "📚 Consider adding more depth: Your content is very simple. "
                "Add technical details or examples for credibility."
            )

        # Keyword recommendations (if keyword provided)
        if target_keyword:
            if not keyword_metrics["in_title"]:
                warnings.append(
                    f"⚠️ Target keyword '{target_keyword}' is missing from the title. "
                    "This is critical for SEO."
                )

            if not keyword_metrics["in_first_para"]:
                recommendations.append(
                    f"💡 Add '{target_keyword}' to the first paragraph for better keyword prominence."
                )

            if keyword_metrics["in_headings"] == 0:
                recommendations.append(
                    f"📌 Include '{target_keyword}' in at least one H2 or H3 heading."
                )

            density = keyword_metrics["density"]
            if density < 0.5:
                recommendations.append(
                    f"🔍 Keyword density is low ({density:.2f}%). "
                    f"Consider using '{target_keyword}' {2-keyword_metrics['count']} more times naturally."
                )
            elif density > 2.5:
                warnings.append(
                    f"⚠️ Keyword density is high ({density:.2f}%). "
                    "Reduce keyword usage to avoid appearing spammy."
                )

        # Structure recommendations
        h2_count = heading_count.get("h2", 0)
        h3_count = heading_count.get("h3", 0)

        if word_count > 500 and h2_count == 0:
            warnings.append(
                "⚠️ No H2 headings found. Add clear section headings to improve structure."
            )
        elif word_count > 500 and h2_count == 1:
            recommendations.append(
                "📝 Add 1-2 more H2 headings to break content into logical sections."
            )

        if heading_count.get("h1", 0) > 1:
            warnings.append(
                "⚠️ Multiple H1 headings detected. Use only one H1 (usually the title)."
            )

        # Length recommendations
        if word_count < 300:
            warnings.append(
                f"⚠️ Content is too short ({word_count} words). "
                "Aim for at least 600 words for better SEO."
            )
        elif word_count < 600:
            recommendations.append(
                f"📏 Content length is {word_count} words. "
                "Consider expanding to 800-1000 words for better depth."
            )
        elif word_count > 3000:
            recommendations.append(
                "📚 Very long content (3000+ words). "
                "Consider breaking into a series or adding a table of contents."
            )

        # Sentence length
        avg_sentence_length = word_count / sentence_count if sentence_count > 0 else 0
        if avg_sentence_length > 25:
            recommendations.append(
                "✂️ Average sentence length is high. Break long sentences for better readability."
            )

        # Paragraph density
        if paragraph_count > 0:
            words_per_para = word_count / paragraph_count
            if words_per_para > 300:
                recommendations.append(
                    "📄 Paragraphs are too long. Break them up for better scannability."
                )

        # If everything looks good
        if not recommendations and not warnings:
            recommendations.append(
                "✅ Excellent! Your content follows SEO best practices."
            )

        return recommendations, warnings


# Singleton instance
_analyzer = None


def get_seo_analyzer() -> SEOAnalyzer:
    """Get singleton SEO analyzer instance."""
    global _analyzer
    if _analyzer is None:
        _analyzer = SEOAnalyzer()
    return _analyzer
