# Corpus Deduplication Verification Report

## 1. Executive Summary

- Target Category: Artikel Wisata Nusantara
- Similarity Threshold: > 95.0% text similarity
- Initial Raw Corpus Count: 741 documents
- Total Duplicates Detected & Removed: 2 documents
  - Exact Duplicates (Hash Collision): 2 documents
  - Near-Duplicates (>95% Similarity): 0 documents
- Final Clean Corpus Count: 739 unique documents
- Compliance Status: Verified (>= 500 unique documents requirement met)

## 2. Methodology & Detection Architecture

The deduplication engine implements a two-stage filter:

1. Exact Hash Matching: SHA-256 hash comparison across normalized text (case-folded, punctuation-stripped, and whitespace-collapsed). Identifies syndicated articles and verbatim reposts.
2. Near-Duplicate Matching: Blended character 5-gram Jaccard similarity (60% weight) and word-token Jaccard similarity (40% weight). Identifies articles with minor editorial edits, footer additions, or promotional CMS variations exceeding 0.95 similarity.

## 3. Corpus Source Distribution

| Source Portal | Documents |
| :--- | :--- |
| `anekatempatwisata` | 200 |
| `indonesiatravel` | 239 |
| `nativeindonesia` | 300 |

## 4. Sample Detected Duplicate Pairs

| No | Duplicate ID | Retained Primary ID | Similarity | Type | Title |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `wisata_raw_0277` | `wisata_raw_0273` | 1.0000 | exact_hash | Refreshing Retreat To Enjoy Near Prambanan Yogyakarta |
| 2 | `wisata_raw_0434` | `wisata_raw_0412` | 1.0000 | exact_hash | Menikmati Spa dan Resort di Bintan: Rekomendasi dan Tips Memilih Spa dan Resort di Bintan |

## 5. Verification Conclusion

All 2 duplicate documents were isolated from the production corpus. The clean corpus containing 739 unique documents is saved in `data/processed/corpus_clean.json` and `data/processed/corpus_clean.csv` for indexing and retrieval evaluation.
