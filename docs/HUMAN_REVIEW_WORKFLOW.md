# Human Review Workflow

## Overview

Human review workflow enables quality control and validation of ingested chunks through:
- Chunk approval/rejection
- Sensitive data flagging and redaction
- OCR quality assessment
- Duplicate detection and merging
- Comprehensive audit trail

## Workflow Stages

### Stage 1: Automatic Pre-Review

When chunks are ingested, automatic systems assess:

**Sensitive Data Detection**:
- Pattern matching for credentials (passwords, API keys, tokens)
- Network information (IP addresses, server names)
- User identifiers (emails, employee IDs)
- Database connection strings

**OCR Quality Assessment**:
- Character confusion indicators (l/1, O/0, |)
- Text coherence and structure
- Confidence scoring (0-1)

**Duplicate Detection**:
- SHA-256 hash comparison
- Similarity scoring
- Potential merge candidates

### Stage 2: Review Queue

Chunks are placed in review queue with priority:

**High Priority (Automatic Flagging)**:
- Sensitive data detected
- Low OCR confidence (< 0.75)
- Potential duplicates
- Encoding issues

**Normal Priority**:
- Random sample (1 in 20 chunks)
- Large chunks (> 5000 chars)
- Chunks with mixed content

**Queue Status**:
```
Pending:    24  (0.8% of total)
Flagged:    12  (0.4%)
Approved:   1856 (63.2%)
Rejected:   42   (1.4%)
Completion: 87.5%
```

### Stage 3: Human Review

Reviewer receives next chunk in queue:

**Review Interface**:
1. Display chunk content
2. Show automatic flags
3. Allow manual actions:
   - **Approve**: Accept chunk as-is
   - **Reject**: Remove chunk from index
   - **Flag**: Mark for specific issue
   - **Merge**: Combine with duplicate
   - **Revise**: Mark for modification

**Available Flags**:
- `SENSITIVE_DATA`: Credentials, PII, internal info
- `OCR_QUALITY`: Low confidence, visible errors
- `TRUNCATION`: Content incomplete or cut off
- `ENCODING`: Character corruption, mixed encoding
- `DUPLICATE`: Matches existing content
- `UNCLEAR_BOUNDARY`: Chunk splits mid-thought

### Stage 4: Action Resolution

**For Approved Chunks**:
- Mark active in index
- Update quality metrics
- Record reviewer metadata

**For Flagged Chunks**:
- Route to specialist queue
- Sensitive data → Redaction team
- OCR issues → Re-processing queue
- Duplicates → Merge coordination

**For Rejected Chunks**:
- Remove from index
- Archive for audit trail
- Update failure statistics

## Implementation

### Core Classes

**ChunkReview**:
```python
@dataclass
class ChunkReview:
    chunk_id: int
    status: ReviewStatus  # pending/approved/rejected/flagged
    reviewer_notes: str
    flags: list[FlagType]
    approval_timestamp: str
    reviewer_id: str
    merge_with_chunk_id: int
    ocr_confidence: float
```

**ReviewStatus** enum:
- `PENDING`: Awaiting human review
- `APPROVED`: Accepted by human
- `REJECTED`: Removed by human
- `FLAGGED`: Has specific issue
- `NEEDS_REVISION`: Requires modification

**FlagType** enum:
- `SENSITIVE_DATA`
- `OCR_QUALITY`
- `TRUNCATION`
- `ENCODING`
- `DUPLICATE`
- `UNCLEAR_BOUNDARY`

**ReviewQueue**:
```python
@dataclass
class ReviewQueue:
    pending_count: int
    flagged_count: int
    approved_count: int
    rejected_count: int
    completion_percentage: float
    flag_percentage: float
```

### API Usage

**Initialize Workflow**:
```python
from scripts.human_review import HumanReviewWorkflow
from pathlib import Path

workflow = HumanReviewWorkflow(Path("output/index.db"))
```

**Get Next Chunk for Review**:
```python
next_chunk = workflow.get_next_for_review()
if next_chunk:
    print(f"Chunk {next_chunk.chunk_id} from {next_chunk.filename}")
```

**Approve Chunk**:
```python
workflow.approve_chunk(
    chunk_id=1247,
    reviewer_id="alice@org",
    notes="Verified format and content quality"
)
```

**Flag Sensitive Data**:
```python
from scripts.human_review import FlagType

workflow.flag_chunk(
    chunk_id=1246,
    flag_type=FlagType.SENSITIVE_DATA,
    reviewer_id="alice@org"
)
```

**Mark for Merge**:
```python
workflow.mark_for_merge(
    chunk_id=1245,
    merge_with_id=1240,
    reviewer_id="alice@org"
)
```

**Get Review Statistics**:
```python
stats = workflow.get_review_statistics()
print(f"Completion: {stats['completion_percentage']:.1f}%")
print(f"Flags: {stats['flag_distribution']}")
```

**Export Review Report**:
```python
workflow.export_review_report(Path("output/review_report.md"))
```

## Dashboard Integration

**Review Queue Tab**:
- Next chunk preview
- Quick action buttons (Approve/Reject/Flag)
- Batch operations (Approve 5, Flag duplicates)
- Recent activity timeline

**Sensitive Data Queue Tab**:
- Flagged items by type
- Redaction status tracking
- Batch redaction interface
- Compliance audit trail

**OCR Quality Tab**:
- Confidence distribution histogram
- Low-confidence chunks highlighted
- Retrain/manual review options
- Quality improvement tracking

## Review Best Practices

### For Reviewers

**Approval Criteria**:
- ✓ Content is complete and coherent
- ✓ No sensitive data present
- ✓ Chunk boundaries make sense
- ✓ Encoding is valid UTF-8
- ✓ No obvious duplicates

**Rejection Criteria**:
- ✗ Chunk is corrupted or unreadable
- ✗ Sensitive data cannot be redacted
- ✗ Content is not relevant to query domain
- ✗ Multiple encoding issues
- ✗ Duplicate of existing chunk

**Flag Decisions**:
- `SENSITIVE_DATA`: When PII or credentials visible
- `OCR_QUALITY`: When visual corruption present
- `TRUNCATION`: When content obviously incomplete
- `DUPLICATE`: When matches existing chunk > 90%
- `UNCLEAR_BOUNDARY`: When chunk logic is split

### For Operators

**Daily Workflow**:
1. **Morning**: Check review queue depth
2. **Distribute**: Assign reviews to team
3. **Monitor**: Track completion rates
4. **Escalate**: Route flagged items to specialists
5. **Report**: Generate daily metrics

**SLA Targets**:
- **Pending items**: < 5% of total chunks
- **Average resolution time**: < 2 minutes per chunk
- **Approval rate**: 85-90% (not all should approve)
- **Flag rate**: 5-10% (expected variance)
- **Completion**: 100% within 2 weeks

## Batch Processing

**Auto-Flag Sensitive Data**:
```python
processor = BatchReviewProcessor(db_path)

for chunk_id in range(1, 1000):
    if processor.auto_flag_sensitive_data(chunk_id):
        workflow.flag_chunk(chunk_id, FlagType.SENSITIVE_DATA)
```

**Assess OCR Quality**:
```python
for chunk_id in range(1, 1000):
    confidence = processor.assess_ocr_quality(chunk_id)
    workflow.set_ocr_confidence(chunk_id, confidence)
    
    if confidence < 0.75:
        workflow.flag_chunk(chunk_id, FlagType.OCR_QUALITY)
```

## Performance Metrics

**Review Queue Metrics**:
```
Pending:      24 (0.8%)
Flagged:      12 (0.4%)
Approved:   1,856 (63.2%)
Rejected:      42 (1.4%)
Total:      2,934 chunks

Completion: 87.5%
Flag Rate:  6.8%
Rejection Rate: 1.4%
```

**OCR Quality Distribution**:
```
0.95-1.0:  62% (excellent)
0.85-0.95: 28% (good)
0.70-0.85: 7% (fair, needs review)
< 0.70:    3% (poor, action required)
```

**Reviewer Productivity**:
```
alice@org:    245 reviews (avg 1.2 min each)
bob@org:      187 reviews (avg 1.5 min each)
charlie@org:  142 reviews (avg 1.1 min each)
```

## Integration Points

**With Ingestion Pipeline**:
- Automatic flagging during ingestion
- Review queue population
- Quality score updates

**With Retrieval**:
- Approved chunks only in index
- Quality scores factor into ranking
- Flagged chunks excluded from results

**With Dashboard**:
- Real-time queue status
- Review interface
- Statistics visualization

## Troubleshooting

**High Flag Rate (> 15%)**:
- Check automatic detection sensitivity
- Review ingestion source quality
- May indicate data quality issues

**Low Completion Rate (< 70%)**:
- Increase review team size
- Optimize review interface
- Consider auto-approval for obvious cases

**Sensitive Data Not Detected**:
- Update pattern library
- Review flagged vs missed items
- Increase manual spot-checking

## Compliance & Audit

**Audit Trail**:
- All approvals/rejections logged with timestamp
- Reviewer identity recorded
- Review notes preserved
- Change history maintained

**Data Retention**:
- Rejected chunks retained for 90 days
- Redaction history maintained
- Review statistics archived
- Compliance reports available

**Reporting**:
```
Review Activity Report
- Daily/weekly completion rates
- Reviewer productivity metrics
- Flag distribution analysis
- Quality trend analysis
- Compliance verification
```
