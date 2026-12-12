"""Text analysis (CFA supplementary, Module 10): management confidence in earnings calls.

Design: docs/09_management_confidence_design.md. Like the other non-UI packages, nothing here imports Streamlit.
  settings.py    loads config/nlp/confidence.yaml (word lists, weights, transcript hints)
  text.py        words, contractions, light stemming, phrase matching
  transcript.py  reads .txt/.pdf/pasted text, splits it by speaker, assigns roles, builds remarks and Q&A pairs
  confidence.py  the scoring rules (C1-C4 and the 0-100 index) and the call-level summary
"""
