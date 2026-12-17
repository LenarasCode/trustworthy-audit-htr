"""TrustLog: thin end-to-end slice of the HTR compliance platform (Assignment 2, course work).

Workflow implemented here (critical workflow WF-1):
  upload scan -> store (SHA-256) -> segment into lines -> recognize (Recognizer port)
  -> confidence gating -> compliance rules -> flags with evidence -> reviewer decision
  -> hash-chained audit log.

Prior work reused unchanged: src/line_pipeline.py (line segmentation) and
src/geo_dictionary.py (vocabulary, post-correction), see README "Prior work".
"""
__version__ = "0.1.0"
