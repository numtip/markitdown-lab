# Thai Language Validation

## Overview

This document covers Thai language support validation across the MarkItDown ingestion pipeline. Thai is a complex writing system with unique challenges for text processing, segmentation, and retrieval.

## Thai Language Challenges

### 1. Character Encoding
- **Unicode Block**: U+0E00 to U+0E7F (Thai)
- **Combining Marks**: Tones, vowels above/below consonants
- **Text Direction**: Left-to-right (unlike some scripts)

### 2. Word Segmentation
- **No spaces between words**: Thai doesn't use spaces to mark word boundaries
- **Chunking risk**: Naive splitting can break words mid-character
- **Combining mark orphaning**: Tones/marks must stay with parent consonant

### 3. Character Composition
- **Consonants**: 21 consonant symbols (U+0E01-U+0E1A)
- **Vowels**: 4 independent vowels + marks (U+0E30-U+0E3A, U+0E34-U+0E37)
- **Tones**: 4 tone marks (U+0E47-U+0E4A)
- **Special marks**: Combining marks for emphasis, diacritics (U+0E4B-U+0E4D)

## Validation Metrics

### Character-Level Analysis

Each chunk analyzed for:
- **Thai Percentage**: Ratio of Thai characters to total characters
- **Orphan Combining Marks**: Tones/vowels without parent consonant
- **Character Distribution**: Consonants, vowels, tones, digits, spaces
- **Encoding Validity**: UTF-8 compliance, no mixed encodings

### Quality Scoring

**Thai Quality Score** (0-1):
- `1.0`: Pure Thai, valid UTF-8, no orphan marks, no mid-word breaks
- `0.9`: High-quality Thai with minor issues
- `0.7`: Mixed language (< 50% Thai)
- `0.5`: Encoding issues or orphan combining marks
- `0.0`: Invalid UTF-8 or no Thai content

### Chunk Quality Issues

**Potential Mid-Word Breaks**:
- Thai doesn't use spaces, so chunk boundaries can split words
- Detected by finding lines ending with Thai consonants
- Score reduced if multiple potential breaks detected

**Orphan Combining Marks**:
- Tone/vowel marks appearing without parent consonant
- Indicates encoding corruption or improper chunking
- Reduces quality score by 50%

**Encoding Inconsistency**:
- Mixed UTF-8 and legacy encoding (cp874, iso-8859-11)
- Reduces quality score by 10%

## Retrieval Quality for Thai

### Query Language Detection

Queries classified as:
- **Thai**: > 50% Thai characters
- **Mixed**: 10-50% Thai characters
- **English**: < 10% Thai characters

### Language-Relevant Scoring

**Language Relevance Metric** (0-1):
- Thai query → measure Thai results ratio
- Mixed query → measure Thai + mixed results ratio
- English query → any results acceptable (relevance = 1.0)

### Expected Performance

**Thai Content Database**:
- Pure Thai chunks: > 85% quality score
- Mixed language: 70-85% quality score
- Thai query retrieval: 80%+ language-relevant results

## Implementation Details

### thai_validation.py Module

**Classes**:
- `ThaiCharacterMetrics`: Per-character analysis
- `ThaiChunkMetrics`: Chunk-level Thai metrics
- `ThaiRetrievalMetrics`: Retrieval quality for Thai queries
- `ThaiLanguageValidator`: Main validator class

**Key Methods**:
```python
# Analyze all chunks in database
analysis = validator.analyze_thai_content()

# Analyze retrieval results for Thai query
metrics = validator.analyze_thai_retrieval(query, results)

# Generate validation report
report = validator.generate_report(analysis)
```

### Character Range Detection

```python
THAI_RANGE = range(0x0E00, 0x0E80)
THAI_COMBINING_MARKS = {0x0E31, 0x0E34, 0x0E35, ...}
THAI_CONSONANTS = set(chr(i) for i in range(0x0E01, 0x0E2F))
THAI_VOWELS = set(chr(i) for i in range(0x0E30, 0x0E3B))
THAI_TONES = set(chr(i) for i in range(0x0E47, 0x0E4E))
```

## Testing Recommendations

### 1. Pure Thai Documents

Test with native Thai text:
- Thai PDFs (pure Thai content)
- Thai Wikipedia articles
- Thai legal documents
- Thai literature excerpts

**Validate**:
- Thai percentage: > 90%
- Quality score: > 0.95
- No orphan combining marks
- UTF-8 compliance: 100%

### 2. Mixed Language Documents

Test with Thai + English:
- Technical documentation (Thai + English)
- Bilingual articles
- Code comments in Thai
- Mixed metadata

**Validate**:
- Thai percentage: 20-70%
- Quality score: 0.70-0.85
- Proper language boundaries
- Consistent encoding

### 3. Encoding Robustness

Test with legacy encodings:
- Documents converted from cp874
- ISO-8859-11 encoded files
- Corrupted UTF-8 sequences
- Mixed encoding files

**Validate**:
- Detection of mixed encodings
- Graceful degradation
- Clear error reporting

### 4. Retrieval Accuracy

Test with Thai queries:
- Single Thai words
- Thai phrases (no spaces)
- Mixed Thai-English queries
- Typos in Thai

**Validate**:
- Language relevance: > 80%
- Chunk quality: average > 0.80
- No encoding errors in results

## Performance Baselines

### Expected Metrics (8-CPU system)

| Operation | Duration | Result |
|-----------|----------|--------|
| Analyze 1,000 Thai chunks | < 500ms | Per-chunk metrics |
| Analyze retrieval (10 results) | < 100ms | Quality metrics |
| Thai quality check | < 5ms | Per-chunk |

### Scalability

- **1K chunks**: < 1 second
- **10K chunks**: < 10 seconds
- **100K chunks**: < 100 seconds

## Common Issues and Solutions

### Issue: Orphan Combining Marks

**Symptom**: Thai characters with detached marks
**Cause**: Improper chunking or encoding conversion
**Solution**: 
- Check chunk boundaries don't split Thai words
- Verify UTF-8 encoding consistency
- Use MarkItDown's Thai-aware chunking (if available)

### Issue: Low Retrieval Relevance for Thai

**Symptom**: Thai queries return mostly English results
**Cause**: 
- Tokenization doesn't handle Thai no-space boundaries
- Embedding model not Thai-optimized
**Solution**:
- Use Thai segmentation library (PyThaiNLP)
- Fine-tune embeddings on Thai text
- Increase Thai query weight in hybrid search

### Issue: Mixed Encoding in Dataset

**Symptom**: UTF-8 validation errors, mojibake in output
**Cause**: Legacy Thai content in cp874/ISO-8859-11
**Solution**:
- Pre-convert all files to UTF-8
- Detect and repair encoding before ingestion
- Use `chardet` for automatic detection

## Quality Thresholds

**For Production**:
- **Average Thai Quality**: ≥ 0.90
- **Thai Percentage in DB**: ≥ 80% of target
- **Orphan Marks**: < 1% of chunks
- **Encoding Valid**: 100% of chunks
- **Retrieval Relevance**: ≥ 80%

**For Staging**:
- **Average Thai Quality**: ≥ 0.80
- **Thai Percentage**: ≥ 60% of target
- **Orphan Marks**: < 5% of chunks
- **Encoding Valid**: ≥ 95% of chunks
- **Retrieval Relevance**: ≥ 70%

## Integration with Pipeline

### Before Ingestion

```python
from scripts.thai_validation import ThaiLanguageValidator

validator = ThaiLanguageValidator(db_path)
analysis = validator.analyze_thai_content()

# Check quality meets threshold
if analysis['chunk_quality']['avg_quality_score'] < 0.80:
    print("⚠️  Thai content quality below threshold")
    # Reject or remediate
```

### After Retrieval

```python
# Analyze retrieval results for Thai query
metrics = validator.analyze_thai_retrieval(query, results)

if metrics.language_relevance < 0.70:
    # Flag for review or re-ranking
    print(f"⚠️  Low language relevance: {metrics.language_relevance:.2f}")
```

## Future Enhancements

1. **Thai Segmentation**: Integrate PyThaiNLP for proper word boundaries
2. **Script Detection**: Identify script automatically (Thai, English, etc.)
3. **Transliteration Support**: Handle Thai-Latin transliteration
4. **Tone Normalization**: Handle variant tone marks
5. **Regional Variants**: Support Lao, Khmer scripts (similar characteristics)

## References

- Unicode Thai Block: U+0E00 to U+0E7F
- Thai Language Resources: https://en.wikipedia.org/wiki/Thai_script
- PyThaiNLP: https://github.com/PyThaiNLP/pythainlp
- MarkItDown Thai Support: (pending LLM updates)
